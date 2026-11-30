# InsightFlow AI — architecture and implementation review

Reviewed: 27 October 2026. Scope: the local workspace, including application source, migrations, dependency manifests, configuration structure, documentation, and repository state. This describes the code present locally; it does not establish what is deployed elsewhere.

## Overall assessment

InsightFlow AI is an early backend prototype for an Instagram growth intelligence platform. It has functioning user authentication, basic role checks, a synchronous Meta Graph API adapter, and persistence for an Instagram account's identity. It does not yet implement the analytics or AI implied by the product description.

The backend is a small modular monolith. Its routes, services, schemas, models, and external client are reasonably separated. This is a practical foundation to extend. The main obstacles are incomplete data ingestion and ownership, several confirmed security and correctness bugs, and missing product and operational layers. There is no evidence that microservices are needed at this stage.

## Architecture

```text
API consumer / Swagger UI
        |
        v
FastAPI application — app/main.py
        |
        +-- /auth/*
        |      routes -> service -> SQLAlchemy User -> database
        |      dependencies -> JWT validation -> user lookup -> active/role checks
        |
        +-- /instagram/*
               routes -> InstagramService -> InstagramClient -> Meta Graph API
                              |
                              +-- profile sync -> InstagramAccount -> database

Settings: Pydantic Settings + backend/.env
Database: synchronous SQLAlchemy engine/session + configured PostgreSQL/psycopg
Schema changes: Alembic, four revisions
Frontend / analytics / AI / planning / reports: no implementation
```

The two functional areas are currently disconnected: authentication establishes an application user, while Instagram requests use one globally configured Instagram account and token regardless of the caller.

### Backend technology

- Python 3.13+ is declared in `backend/pyproject.toml`; `.python-version` specifies 3.13. The existing virtual environment runs Python 3.13.2.
- FastAPI handles routing, dependency injection, OpenAPI, and request/response validation through Pydantic.
- SQLAlchemy 2 uses typed declarative models and synchronous sessions. PostgreSQL is the configured database technology, using psycopg.
- Alembic manages migrations. The revision chain is users -> user role -> Instagram accounts -> Instagram media.
- Passlib/bcrypt hashes passwords. python-jose signs and validates JWTs.
- httpx performs synchronous Graph API requests, each with a 30-second timeout.
- uv dependency metadata and `uv.lock` are present. Uvicorn is declared as the application server.

### Request and resource lifecycle

`app/main.py` creates the application and includes the auth and Instagram routers. A lifespan function checks database connectivity with `SELECT 1`. It catches connection errors, prints them, and still permits startup. The root endpoint always reports that the backend is running, so it is not a database readiness check.

`get_db()` creates a session per dependency invocation and closes it afterward. Services explicitly commit and refresh writes. Database access and outbound HTTP are synchronous; the route functions are ordinary `def` functions, so FastAPI runs them through its synchronous handler machinery. These calls occupy worker capacity during I/O, but this is not an async-handler/event-loop blocking bug.

`InstagramService` and its client are constructed when the routes module is imported. The client captures the configured token, account ID, and API version then; changing those settings requires a restart. Settings themselves are validated at import time, and all fields—including Meta fields—are required even to use auth alone.

### Directory status

- `backend/app/auth`: implemented routes, schemas, service, JWT/password helpers, active-user and role dependencies.
- `backend/app/instagram`: implemented routes, response schemas, service, endpoint/field constants, and HTTP client.
- `backend/app/models`: User, InstagramAccount, and InstagramMedia SQLAlchemy models.
- `backend/app/database`, `config`, and `exceptions`: session/base setup, environment settings, and auth exceptions.
- `backend/alembic`: migration environment and four migration source files.
- `backend/app/admin`, `ai`, `analytics`, `api`, and `common`: empty package initializers; no feature implementation. The admin demonstration route is inside auth.
- `backend/app/core`, `dependencies`, `planner`, and `reports`: empty directories.
- `frontend`, `docker`, and `backend/tests`: empty directories. `docs` was empty before this review was added.

## Implemented behavior

### Authentication

1. `POST /auth/register`: accepts username, email, and password; validates their basic shape; checks existing email and username; hashes the password; creates a user; returns a public user schema with HTTP 201. Duplicate registrations return HTTP 409 in the normal sequential case.
2. `POST /auth/login`: accepts OAuth2 form data. The form field named `username` is interpreted as an email address. It verifies credentials and returns a bearer JWT containing user ID in `sub`, email, role, and expiration.
3. `GET /auth/me`: validates the bearer token, loads the user from the database, rejects inactive users, and returns `UserResponse` without the password hash.
4. `GET /auth/profile`: uses the same active-user dependency but returns the raw ORM user without a response schema. This exposes `hashed_password` in the tested response.
5. `GET /auth/admin`: checks the user's current database role and returns a greeting only for the exact role `admin`. Registration defaults to `user`; there is no admin-management API.

The database lookup on protected requests is useful: role and active-state changes can take effect without waiting for an existing token to expire. There is no refresh-token system, logout/revocation mechanism, password reset, email verification, or user-management implementation.

### Instagram integration

1. `GET /instagram/profile`: retrieves username, follower count, following count, and media count from Meta, with a typed response.
2. `POST /instagram/sync`: retrieves the profile, looks up the globally configured account ID, and inserts or updates the username in `instagram_accounts`. Repeated sequential calls update one account row.
3. `GET /instagram/media`: retrieves one page of the account's own media and one page of collaborative media, merges them, and deduplicates by media ID. When the same ID appears in both responses, the collaborative entry replaces the earlier entry.
4. `GET /instagram/collaborative-media`: returns the client's collaborative-media response.
5. `GET /instagram/media/{media_id}`: requests the supplied media ID directly through the global Meta token. No application-level account ownership check exists.

Media fields requested are ID, caption, media type, media URL, permalink, and timestamp. There are no insights requests or retrieval of engagement/performance metrics in this code. The collaborative-media call exists, but its compatibility with the configured Meta version, token permissions, and real account was not verified against Meta.

### Data model

`users` stores a unique username and email, hashed password, active flag, role, and creation/update timestamps.

`instagram_accounts` stores a unique external Instagram account ID, username, and timestamps. It does not store the follower/following/media counts returned by profile reads, a token, or an owning user ID.

`instagram_media` has a model and migration for a unique external media ID, external account ID, media type, media URL, permalink, caption, media timestamp, and audit timestamps. No application service writes or reads these records yet.

There are no foreign keys or ORM relationships linking users to Instagram accounts or media to account rows. Account IDs in media are plain strings. There are no metric-history, insight, recommendation, report, or scheduled-job tables.

## Complications and concrete defects

### Highest priority: response and access boundaries

**Password hash exposure — confirmed.** `backend/app/auth/routes.py:55` returns the ORM user without `UserResponse`. In an authenticated smoke check, `/auth/profile` included `hashed_password`. This is a password hash, not plaintext, and the observed endpoint exposes the caller's own row; the review did not establish access to other users' rows. Nevertheless, it should never be returned to API clients. Apply the existing public schema or remove the duplicate route.

**All Instagram routes are anonymous — confirmed.** The router and handlers have no auth dependency. Mock-backed requests without a bearer token successfully read a profile/media and wrote an account row through `/instagram/sync`. The server's Meta token is used on behalf of any caller. Add active-user authentication and ownership enforcement across these operations. Merely adding JWT validation will not provide tenant isolation while the account/token remain global.

**Credential hygiene and missing ignore rules — observed.** `backend/alembic.ini:89` contains a literal database credential. Its value is intentionally omitted here. The root `.gitignore` is empty and `backend/.env` exists. Git reports all project files as untracked and has no valid HEAD, so there is no evidence of a committed credential leak or remote backup from this local repository. A broad future add could still include `.env` and generated files. Move the migration URL into environment-driven configuration, populate ignore rules and a safe environment example, and replace the database credential before sharing if it is real or reused.

**Verbose SQL logging — observed.** `backend/app/database/session.py` sets `echo=True`. SQL parameter logs can contain email addresses and password hashes during writes. Disable this for normal operation and use deliberate structured logging with redaction.

### High priority: ingestion and data correctness

**Media storage is only scaffolded.** A media model/table is not a media ingestion pipeline. Profile sync stores only identity; media reads save zero media rows. Analytics and reports cannot reliably work from local data until ingestion, updates, and historical snapshots exist.

**Pagination is incomplete.** The client returns the first response for each collection, without following cursors. The combined-media service also removes `paging` entirely. A mock with a next page confirmed that clients receive only merged `data`, with no continuation information. Larger accounts will have incomplete datasets.

**Collaborative media is a hard dependency of the main media endpoint.** Own media is fetched first and collaborative media second. If the second call fails, the successful first result is discarded by the failed request. There is no explicit partial-success behavior. The two calls are sequential and can each spend up to the configured timeout.

**Upstream failures become generic server errors.** `raise_for_status()`, network timeouts, JSON errors, and response-shape problems have no application-level translation. A simulated httpx read timeout returned HTTP 500. There are no retry/backoff rules, rate-limit handling, pooled client lifecycle, or cache. Handle distinct upstream errors deliberately and decide what clients should retry.

**No ownership or referential integrity.** The database cannot say which user owns an account, and it does not enforce media/account relationships. Decide whether an Instagram account may belong to one user or be shared by a workspace, then encode that design in relations and route checks. A multi-user product also needs a real account-connection flow and per-account token lifecycle rather than manual global environment edits.

### Authentication edge cases

- Inactive users can obtain tokens: login does not inspect `is_active`. The same user is correctly blocked by `/auth/me`. Smoke checks returned 200 for inactive login and 403 for protected profile access.
- A validly signed token with a nonnumeric `sub` reaches `int(user_id)` without validation and returns HTTP 500. Ordinary malformed or invalid-signature tokens are handled separately; this finding does not imply an unauthenticated attacker can forge a token.
- Password input permits up to 100 characters, but the installed bcrypt stack accepts distinct passwords sharing the first 72 bytes as equivalent. This was reproduced with synthetic inputs. Input character limits do not enforce a byte limit, especially for multibyte text. Define a consistent password hashing and length policy.
- Duplicate checks occur before inserts. Concurrent requests can pass those checks together, with the unique constraint then raising an unhandled error. Account sync has the same check-then-insert race. Transactions/upsert behavior and constraint-error handling need explicit treatment. Session closure cleans up the request, but it does not turn an integrity error into a useful API response.
- No application-level login throttling or abuse controls are present.

### Operations and maintainability

- Application and migration database URLs come from different sources: app settings versus a literal Alembic configuration value. They can accidentally point to different databases.
- Database startup failures do not prevent startup, and `/` still reports success. There is no separate readiness endpoint that checks required dependencies.
- All models use naive timestamps with `datetime.utcnow`; media timestamps have no implemented parsing/storage path yet. Establish a consistent UTC/timezone policy before storing history.
- No frontend code, CORS policy, Dockerfile, compose definition, deployment configuration, CI workflow, or meaningful test suite exists in the inspected project. CORS becomes relevant if a future browser frontend uses a different origin.
- The root README only explains manually acquiring a Meta token; the backend README and `.env.example` are empty. Installation, database creation, migrations, startup, required variables, and Meta setup are undocumented.
- `structure.txt` is a generated directory dump dominated by virtual-environment files, rather than an architecture document. Bytecode caches for multiple Python versions also remain in the workspace.
- Some schemas/constants/imports and commented-out code are unused. `app/database/base.py` imports models with a wildcard while those models import `Base`, creating avoidable import coupling. The observed app import succeeds; this is maintainability debt rather than a proven startup failure.
- API/package versions differ: FastAPI metadata says 1.0.0 while the project manifest says 0.1.0.
- Git has no commit and lists the project as untracked. The local checkout therefore has no committed rollback baseline. This does not establish whether another backup exists elsewhere.

## Verification performed

All 34 Python source files in the application and migrations parsed successfully. The existing virtual environment imported the app successfully and produced an OpenAPI specification with 11 application operations, excluding FastAPI's documentation endpoints. All five Instagram operations lacked declared security requirements.

An isolated in-process FastAPI TestClient used a temporary SQLite in-memory database, synthetic JWT secrets/tokens, synthetic user data, and mocked Meta methods. No configured PostgreSQL connection or real Meta API request was used, and no configured database/account data was changed.

Observed results:

- Registration 201; repeated registration 409; valid login 200.
- `/auth/me` 200 with token and 401 without one; the safe response omitted the hash.
- Non-admin request to `/auth/admin` 403.
- `/auth/profile` 200 and included a password-hash field; the field's value was not printed.
- Inactive login 200; inactive `/auth/me` 403.
- Signed nonnumeric subject 500; simulated upstream timeout 500.
- Anonymous Instagram profile, sync, and combined-media requests 200 with mocked upstream data.
- Two sequential syncs left one account row. Media reads left zero media rows.
- Own IDs a/b plus collaborative IDs b/c produced three unique results. Upstream pagination was absent from the combined output.
- Two distinct synthetic passwords sharing their first 72 bytes verified against the same bcrypt hash.

These checks establish application behavior in isolation. They do not verify live Meta API compatibility, actual PostgreSQL schema/application state, migration execution on PostgreSQL, production configuration, deployment status, or load capacity. No dependency vulnerability audit was performed.

## Suggested implementation order

1. Fix the password-hash response, protect Instagram routes, remove hardcoded credentials, disable verbose SQL parameter logging, and establish ignore rules before sharing or deployment.
2. Make setup reproducible: safe environment example, consistent app/Alembic URL, clear startup/migration documentation, a first clean Git commit, and focused regression tests for the confirmed defects.
3. Define ownership and account connection: user/account or workspace/account relationships, authenticated Meta connection, account-scoped tokens, expiry/reconnection behavior, and ownership checks.
4. Finish ingestion: persist media, process pagination, use safe idempotent writes, normalize timestamps, and handle upstream/partial failures. Add scheduled work when ingestion needs to run independently of requests.
5. Build the product's data foundation: versioned metric snapshots and supported insights collection, then deterministic analytics such as trends and comparisons.
6. Add a frontend that exposes connection state, ingestion status, and useful analytics. Layer AI recommendations on the collected data, with clear inputs and evaluation, then add planning/reporting features as needed.
7. Add deployment and operational controls appropriate to the real hosting target: readiness, structured redacted logs, monitoring, migrations during release, and CI.

The key dependency is ownership and trustworthy ingestion before analytics, and trustworthy analytics before useful AI recommendations.

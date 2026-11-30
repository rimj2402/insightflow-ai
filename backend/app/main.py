from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine # isse application database se connect krti hai
from app.auth.routes import router as auth_router
from app.instagram.routes import router as instagram_router




@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        print("✅ Connected to PostgreSQL successfully!")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")

    yield


app = FastAPI(
    title="InsightFlow AI",
    description="AI-Powered Instagram Growth Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
def root():
    return {
        "message": "Welcome to InsightFlow AI 🚀",
        "status": "Backend is running successfully"
    }
    
app.include_router(auth_router)
app.include_router(instagram_router)

from app.config.settings import settings


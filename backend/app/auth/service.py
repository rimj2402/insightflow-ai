from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth import schemas
from app.models.user import User
from app.auth.security import (
    get_password_hash,
    verify_password,
    create_access_token,
)

from app.exceptions.auth import (
    EmailAlreadyExistsException,
    UsernameAlreadyExistsException,
    InvalidCredentialsException,
)



def register_user(
    db: Session,
    user_data: schemas.UserCreate
)->User:
    existing_email = (
        db.query(User)
        .filter(User.email == user_data.email)
        .first()
    )
    
    if existing_email:
        raise EmailAlreadyExistsException()

    existing_username = (
        db.query(User)
        .filter(User.username == user_data.username)
        .first()
    )
    
    if existing_username:
        raise UsernameAlreadyExistsException()
    
    hashed_password = get_password_hash(
        user_data.password
    )
    
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password = hashed_password,
    )
    
    db.add(new_user)

    db.commit()

    db.refresh(new_user)
    return new_user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User:

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if user is None:
        raise InvalidCredentialsException()

    if not verify_password(
        password,
        user.hashed_password,
    ):
        raise InvalidCredentialsException()

    return user


def login_user(
    db: Session,
    
    form_data: OAuth2PasswordRequestForm,
    
) -> schemas.Token:

    user = authenticate_user(
    db=db,
    email=form_data.username,
    password=form_data.password,
    )

    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
    }

    access_token = create_access_token(payload)

    return schemas.Token(
        access_token=access_token,
        token_type="bearer",
    )



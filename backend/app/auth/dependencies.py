from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.auth.security import decode_access_token
from app.models.user import User
from app.exceptions.auth import (
    InvalidCredentialsException,
    UserNotFoundException,
    InactiveUserException,
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:

    payload = decode_access_token(token)

    user_id = payload.get("sub")

    if user_id is None:
        raise InvalidCredentialsException()

    user = db.query(User).filter(User.id == int(user_id)).first()

    if user is None:
        raise UserNotFoundException()

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:

    if not current_user.is_active:
        raise InactiveUserException()

    return current_user



def require_role(required_role: str):

    def role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:

        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this resource.",
            )

        return current_user

    return role_checker

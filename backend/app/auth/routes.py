from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from app.auth import schemas, service
from app.database.session import get_db
from app.auth.dependencies import (
    get_current_active_user,
    require_role,
)
from app.models.user import User

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

@router.post(
    "/register",
    response_model=schemas.UserResponse,
    status_code=201,
)
def register(
    user_data: schemas.UserCreate,
    db: Session = Depends(get_db),
):
    return service.register_user(
        db=db,
        user_data=user_data,
    )

@router.post(
    "/login",
    response_model=schemas.Token,
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return service.login_user(
        db=db,
        form_data=form_data,
    )
    
    
@router.get(
    "/me",
    response_model=schemas.UserResponse,
    summary="Get Current User"
)
def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
):
    return current_user

@router.get("/profile")
def profile(
    current_user: User = Depends(get_current_active_user),
):
    return current_user


@router.get("/admin")
def admin_only(
    current_user: User = Depends(require_role("admin")),
):
    return {
        "message": f"Welcome Admin {current_user.username}"
    }




    
    
    

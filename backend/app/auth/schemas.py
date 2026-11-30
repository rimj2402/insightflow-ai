from datetime import datetime

from pydantic import BaseModel, EmailStr, Field,ConfigDict

class UserCreate(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=100
    )
    
    
class UserLogin(BaseModel):
    email: EmailStr

    password: str
    
class UserResponse(BaseModel):
    id: int

    username: str

    email: EmailStr

    is_active: bool

    role: str

    created_at: datetime

    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
    
    
class Token(BaseModel):
    access_token: str

    token_type: str
    
class TokenData(BaseModel):
    email: str | None = None
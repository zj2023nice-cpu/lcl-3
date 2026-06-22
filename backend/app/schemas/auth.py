from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.user import RoleEnum


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str


class UserCreate(BaseModel):
    username: str
    password: str
    role: RoleEnum
    brewery_id: Optional[int] = None


class UserUpdate(BaseModel):
    role: Optional[RoleEnum] = None
    is_active: Optional[int] = None


class UserResponse(BaseModel):
    id: int
    username: str
    role: RoleEnum
    brewery_id: Optional[int]
    created_at: Optional[datetime]
    last_login: Optional[datetime]
    is_active: int

    class Config:
        from_attributes = True

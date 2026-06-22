from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.auth import LoginRequest, TokenResponse, RefreshRequest, PasswordChangeRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    ip = request.client.host
    if not AuthService.check_login_attempts(db, ip):
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Please try again later.")
    user = AuthService.authenticate_user(db, body.username, body.password)
    if not user:
        AuthService.record_login_attempt(db, ip, body.username, False)
        raise HTTPException(status_code=401, detail="Invalid username or password")
    AuthService.record_login_attempt(db, ip, body.username, True)
    return AuthService.create_tokens(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest):
    tokens = AuthService.refresh_access_token(body.refresh_token)
    if not tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return tokens


@router.post("/change-password")
def change_password(
    request: Request,
    body: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ok, msg = AuthService.change_password(db, current_user, body.old_password, body.new_password, request.client.host)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"message": "Password changed successfully"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user

from datetime import datetime, timedelta
from typing import Optional, List

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core import security
from app.models import User, LoginAttempt, AuditLog
from app.schemas.auth import TokenResponse, UserCreate, UserUpdate
from app.utils.password_validator import validate_password

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=settings.BCRYPT_ROUNDS)


class AuthService:

    @staticmethod
    def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return None
        if not pwd_context.verify(password, user.password_hash):
            return None
        if not user.is_active:
            return None
        user.last_login = datetime.utcnow()
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def create_tokens(user: User) -> TokenResponse:
        data = {"sub": str(user.id), "role": user.role.value}
        access_token = security.create_access_token(data)
        refresh_token = security.create_refresh_token(data)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    def refresh_access_token(refresh_token: str) -> Optional[TokenResponse]:
        payload = security.decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            return None
        data = {"sub": payload.get("sub"), "role": payload.get("role")}
        access_token = security.create_access_token(data)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    def check_login_attempts(db: Session, ip: str) -> bool:
        window_start = datetime.utcnow() - timedelta(seconds=settings.LOGIN_FAIL_WINDOW)
        recent_fails = (
            db.query(LoginAttempt)
            .filter(
                LoginAttempt.ip_address == ip,
                LoginAttempt.success == 0,
                LoginAttempt.created_at >= window_start,
            )
            .count()
        )
        if recent_fails >= settings.LOGIN_FAIL_THRESHOLD:
            lockout_start = datetime.utcnow() - timedelta(seconds=settings.LOGIN_LOCKOUT_DURATION)
            last_attempt = (
                db.query(LoginAttempt)
                .filter(
                    LoginAttempt.ip_address == ip,
                    LoginAttempt.success == 0,
                    LoginAttempt.created_at >= lockout_start,
                )
                .order_by(LoginAttempt.created_at.desc())
                .first()
            )
            if last_attempt and last_attempt.created_at >= lockout_start:
                return False
        return True

    @staticmethod
    def record_login_attempt(db: Session, ip: str, username: str, success: bool):
        attempt = LoginAttempt(
            ip_address=ip,
            username=username,
            success=1 if success else 0,
            created_at=datetime.utcnow(),
        )
        db.add(attempt)
        db.commit()

    @staticmethod
    def change_password(db: Session, user: User, old_pw: str, new_pw: str, ip: Optional[str] = None) -> tuple[bool, str]:
        if not pwd_context.verify(old_pw, user.password_hash):
            return False, "旧密码不正确"
        ok, msg = validate_password(new_pw)
        if not ok:
            return False, msg
        user.password_hash = pwd_context.hash(new_pw)
        audit = AuditLog(
            user_id=user.id,
            action="change_password",
            target_type="user",
            target_id=user.id,
            details={"username": user.username},
            ip_address=ip,
        )
        db.add(audit)
        db.commit()
        return True, ""

    @staticmethod
    def create_user(db: Session, user_data: UserCreate, created_by: Optional[User] = None, ip: Optional[str] = None) -> tuple[Optional[User], str]:
        ok, msg = validate_password(user_data.password)
        if not ok:
            return None, msg
        hashed = pwd_context.hash(user_data.password)
        user = User(
            username=user_data.username,
            password_hash=hashed,
            role=user_data.role,
            brewery_id=user_data.brewery_id,
        )
        db.add(user)
        db.flush()
        audit = AuditLog(
            user_id=created_by.id if created_by else None,
            action="create_user",
            target_type="user",
            target_id=user.id,
            details={"username": user.username, "role": user.role.value, "brewery_id": user.brewery_id},
            ip_address=ip,
        )
        db.add(audit)
        db.commit()
        db.refresh(user)
        return user, ""

    @staticmethod
    def get_users_by_brewery(db: Session, brewery_id: int) -> List[User]:
        return db.query(User).filter(User.brewery_id == brewery_id).all()

    @staticmethod
    def update_user(db: Session, user_id: int, update_data: UserUpdate, updated_by: Optional[User] = None, ip: Optional[str] = None) -> Optional[User]:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        changes = {}
        if update_data.role is not None and update_data.role != user.role:
            changes["role"] = {"from": user.role.value, "to": update_data.role.value}
            user.role = update_data.role
        if update_data.is_active is not None and update_data.is_active != user.is_active:
            changes["is_active"] = {"from": user.is_active, "to": update_data.is_active}
            user.is_active = update_data.is_active
        if changes:
            audit = AuditLog(
                user_id=updated_by.id if updated_by else None,
                action="update_user",
                target_type="user",
                target_id=user.id,
                details={"username": user.username, "changes": changes},
                ip_address=ip,
            )
            db.add(audit)
        db.commit()
        db.refresh(user)
        return user

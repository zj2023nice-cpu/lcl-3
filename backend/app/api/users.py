from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import User, RoleEnum
from app.schemas.auth import UserCreate, UserUpdate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/", response_model=UserResponse)
def create_user(
    request: Request,
    body: UserCreate,
    current_user: User = Depends(require_role(RoleEnum.super_admin, RoleEnum.brewery_admin)),
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.username == body.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    if current_user.role == RoleEnum.brewery_admin:
        if body.role == RoleEnum.super_admin:
            raise HTTPException(status_code=403, detail="Cannot create super_admin user")
        if body.brewery_id and body.brewery_id != current_user.brewery_id:
            raise HTTPException(status_code=403, detail="Cannot create users outside your brewery")
        if not body.brewery_id:
            body.brewery_id = current_user.brewery_id
    user, msg = AuthService.create_user(db, body, current_user, request.client.host)
    if not user:
        raise HTTPException(status_code=400, detail=msg)
    return user


@router.get("/", response_model=list[UserResponse])
def list_users(
    current_user: User = Depends(require_role(RoleEnum.super_admin, RoleEnum.brewery_admin)),
    db: Session = Depends(get_db),
):
    if current_user.role == RoleEnum.super_admin:
        return db.query(User).all()
    return AuthService.get_users_by_brewery(db, current_user.brewery_id)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    request: Request,
    user_id: int,
    body: UserUpdate,
    current_user: User = Depends(require_role(RoleEnum.super_admin, RoleEnum.brewery_admin)),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role == RoleEnum.brewery_admin:
        if target.role == RoleEnum.super_admin:
            raise HTTPException(status_code=403, detail="Cannot modify super_admin user")
        if body.role == RoleEnum.super_admin:
            raise HTTPException(status_code=403, detail="Cannot assign super_admin role")
        if target.brewery_id != current_user.brewery_id:
            raise HTTPException(status_code=403, detail="Cannot modify users outside your brewery")
    result = AuthService.update_user(db, user_id, body, current_user, request.client.host)
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result

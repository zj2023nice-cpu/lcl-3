import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Enum, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.core.database import Base


class RoleEnum(enum.Enum):
    super_admin = "super_admin"
    brewery_admin = "brewery_admin"
    brewer = "brewer"
    operator = "operator"
    guest = "guest"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.guest)
    brewery_id = Column(Integer, ForeignKey("breweries.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Integer, nullable=False, default=1)

    brewery = relationship("Brewery", back_populates="users")
    created_recipes = relationship("Recipe", back_populates="creator", foreign_keys="Recipe.created_by")
    assigned_batches = relationship("Batch", back_populates="assignee", foreign_keys="Batch.assigned_to")
    tasting_notes = relationship("TastingNote", back_populates="creator", foreign_keys="TastingNote.created_by")
    audit_logs = relationship("AuditLog", back_populates="user", foreign_keys="AuditLog.user_id")

from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime

from app.core.database import Base


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), nullable=False)
    username = Column(String(64), nullable=True)
    success = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

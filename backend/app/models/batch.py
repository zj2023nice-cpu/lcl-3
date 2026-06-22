import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, Enum, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.core.database import Base


class BatchStatusEnum(enum.Enum):
    planned = "planned"
    mashing = "mashing"
    boiling = "boiling"
    fermenting = "fermenting"
    conditioning = "conditioning"
    packaging = "packaging"
    completed = "completed"
    archived = "archived"


class BrewStageEnum(enum.Enum):
    mash = "mash"
    sparge = "sparge"
    boil = "boil"
    whirlpool = "whirlpool"
    chill = "chill"
    pitch = "pitch"
    primary = "primary"
    dry_hop = "dry_hop"
    cold_crash = "cold_crash"
    package = "package"


class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    batch_number = Column(String(64), nullable=False)
    target_volume_liters = Column(Float, nullable=False)
    status = Column(Enum(BatchStatusEnum), nullable=False, default=BatchStatusEnum.planned)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    recipe_version = relationship("RecipeVersion", back_populates="batches")
    assignee = relationship("User", back_populates="assigned_batches", foreign_keys=[assigned_to])
    log_entries = relationship("BrewLogEntry", back_populates="batch", cascade="all, delete-orphan")
    tasting_notes = relationship("TastingNote", back_populates="batch", cascade="all, delete-orphan")


class BrewLogEntry(Base):
    __tablename__ = "brew_log_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    stage = Column(Enum(BrewStageEnum), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    temperature = Column(Float, nullable=True)
    gravity = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    photo_url = Column(String(512), nullable=True)

    batch = relationship("Batch", back_populates="log_entries")

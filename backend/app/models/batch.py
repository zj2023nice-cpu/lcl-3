import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, Enum, DateTime, ForeignKey, Boolean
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


class OcrStatusEnum(enum.Enum):
    pending = "pending"
    processing = "processing"
    success = "success"
    failed = "failed"
    corrected = "corrected"


class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    equipment_id = Column(Integer, ForeignKey("equipment.id"), nullable=True)
    batch_number = Column(String(64), nullable=False)
    target_volume_liters = Column(Float, nullable=False)
    status = Column(Enum(BatchStatusEnum), nullable=False, default=BatchStatusEnum.planned)
    scheduled_start = Column(DateTime, nullable=True)
    scheduled_end = Column(DateTime, nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    recipe_version = relationship("RecipeVersion", back_populates="batches")
    equipment = relationship("Equipment", back_populates="batches")
    assignee = relationship("User", back_populates="assigned_batches", foreign_keys=[assigned_to])
    log_entries = relationship("BrewLogEntry", back_populates="batch", cascade="all, delete-orphan")
    tasting_notes = relationship("TastingNote", back_populates="batch", cascade="all, delete-orphan")
    photos = relationship("BrewPhoto", back_populates="batch", cascade="all, delete-orphan")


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
    photos = relationship("BrewPhoto", back_populates="log_entry", cascade="all, delete-orphan")


class BrewPhoto(Base):
    __tablename__ = "brew_photos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    log_entry_id = Column(Integer, ForeignKey("brew_log_entries.id"), nullable=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    thumbnail_path = Column(String(512), nullable=True)
    file_size = Column(Integer, nullable=False)
    compressed_size = Column(Integer, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    taken_at = Column(DateTime, nullable=True)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    has_watermark = Column(Boolean, default=False)
    ocr_status = Column(Enum(OcrStatusEnum), default=OcrStatusEnum.pending)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    batch = relationship("Batch", back_populates="photos")
    log_entry = relationship("BrewLogEntry", back_populates="photos")
    uploader = relationship("User")
    gravity_readings = relationship("GravityReading", back_populates="photo", cascade="all, delete-orphan")


class GravityReading(Base):
    __tablename__ = "gravity_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    photo_id = Column(Integer, ForeignKey("brew_photos.id"), nullable=False)
    raw_text = Column(Text, nullable=True)
    extracted_gravity = Column(Float, nullable=True)
    extracted_temperature = Column(Float, nullable=True)
    extracted_ph = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    is_corrected = Column(Boolean, default=False)
    corrected_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    corrected_at = Column(DateTime, nullable=True)
    correction_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    photo = relationship("BrewPhoto", back_populates="gravity_readings")
    corrector = relationship("User", foreign_keys=[corrected_by])

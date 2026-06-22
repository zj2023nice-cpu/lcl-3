import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, Enum, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.core.database import Base


class EquipmentTypeEnum(enum.Enum):
    fermenter = "fermenter"
    bright_tank = "bright_tank"
    brew_house = "brew_house"
    keg = "keg"
    other = "other"


class EquipmentStatusEnum(enum.Enum):
    available = "available"
    in_use = "in_use"
    maintenance = "maintenance"
    cleaning = "cleaning"


class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brewery_id = Column(Integer, ForeignKey("breweries.id"), nullable=False)
    name = Column(String(128), nullable=False)
    type = Column(Enum(EquipmentTypeEnum), nullable=False, default=EquipmentTypeEnum.fermenter)
    capacity_liters = Column(Float, nullable=False)
    status = Column(Enum(EquipmentStatusEnum), nullable=False, default=EquipmentStatusEnum.available)
    location = Column(String(128), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    brewery = relationship("Brewery")
    batches = relationship("Batch", back_populates="equipment")

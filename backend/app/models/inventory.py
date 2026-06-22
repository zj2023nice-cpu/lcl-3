import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Enum, DateTime, Date, ForeignKey
from sqlalchemy.orm import relationship

from app.core.database import Base


class InventoryTypeEnum(enum.Enum):
    malt = "malt"
    hop = "hop"
    yeast = "yeast"
    adjunct = "adjunct"


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brewery_id = Column(Integer, ForeignKey("breweries.id"), nullable=False)
    type = Column(Enum(InventoryTypeEnum), nullable=False)
    name = Column(String(128), nullable=False)
    quantity = Column(Float, nullable=False, default=0)
    unit = Column(String(32), nullable=False)
    potential_yield = Column(Float, nullable=True)
    default_aa = Column(Float, nullable=True)
    harvest_year = Column(Integer, nullable=True)
    storage_temp = Column(Float, nullable=True)
    opened_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    min_stock = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    brewery = relationship("Brewery", back_populates="inventory_items")
    malt_bill_items = relationship("MaltBillItem", back_populates="inventory_item")
    hop_schedule_items = relationship("HopScheduleItem", back_populates="inventory_item")

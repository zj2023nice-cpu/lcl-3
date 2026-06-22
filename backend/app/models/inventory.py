import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Enum, DateTime, Date, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship

from app.core.database import Base


class InventoryTypeEnum(enum.Enum):
    malt = "malt"
    hop = "hop"
    yeast = "yeast"
    adjunct = "adjunct"


class OperationTypeEnum(enum.Enum):
    stock_in = "stock_in"
    stock_out = "stock_out"
    adjust = "adjust"
    check = "check"


class ApprovalStatusEnum(enum.Enum):
    none = "none"
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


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
    history_records = relationship("InventoryHistory", back_populates="inventory_item", cascade="all, delete-orphan")
    cost_batches = relationship("InventoryCostBatch", back_populates="inventory_item", cascade="all, delete-orphan")


class InventoryHistory(Base):
    __tablename__ = "inventory_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    operation_type = Column(Enum(OperationTypeEnum), nullable=False)
    quantity_change = Column(Float, nullable=False)
    quantity_after = Column(Float, nullable=False)
    reason = Column(String(256), nullable=True)
    handler = Column(String(64), nullable=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=True)
    unit_cost = Column(Float, nullable=True)
    total_cost = Column(Float, nullable=True)
    is_abnormal = Column(Boolean, default=False)
    approval_status = Column(Enum(ApprovalStatusEnum), default=ApprovalStatusEnum.none)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    inventory_item = relationship("InventoryItem", back_populates="history_records")
    batch = relationship("Batch")


class InventoryCostBatch(Base):
    __tablename__ = "inventory_cost_batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    quantity_remaining = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    inventory_item = relationship("InventoryItem", back_populates="cost_batches")

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.models.inventory import InventoryTypeEnum


class InventoryItemCreate(BaseModel):
    type: InventoryTypeEnum
    name: str
    quantity: float
    unit: str
    potential_yield: Optional[float] = None
    default_aa: Optional[float] = None
    harvest_year: Optional[int] = None
    storage_temp: Optional[float] = None
    opened_date: Optional[date] = None
    expiry_date: Optional[date] = None
    min_stock: Optional[float] = None


class InventoryItemUpdate(BaseModel):
    type: Optional[InventoryTypeEnum] = None
    name: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    potential_yield: Optional[float] = None
    default_aa: Optional[float] = None
    harvest_year: Optional[int] = None
    storage_temp: Optional[float] = None
    opened_date: Optional[date] = None
    expiry_date: Optional[date] = None
    min_stock: Optional[float] = None


class InventoryItemResponse(BaseModel):
    id: int
    brewery_id: int
    type: InventoryTypeEnum
    name: str
    quantity: float
    unit: str
    potential_yield: Optional[float]
    default_aa: Optional[float]
    harvest_year: Optional[int]
    storage_temp: Optional[float]
    opened_date: Optional[date]
    expiry_date: Optional[date]
    min_stock: Optional[float]
    current_aa: Optional[float] = None
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class StockAlertResponse(BaseModel):
    item_id: int
    name: str
    quantity: float
    unit: str
    min_stock: float
    type: InventoryTypeEnum


class InventoryListResponse(BaseModel):
    items: list[InventoryItemResponse]
    total: int

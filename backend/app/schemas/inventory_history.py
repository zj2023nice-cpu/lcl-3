from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.inventory import OperationTypeEnum, ApprovalStatusEnum


class StockOperationRequest(BaseModel):
    quantity: float
    reason: Optional[str] = None
    handler: Optional[str] = None
    batch_id: Optional[int] = None
    unit_cost: Optional[float] = None
    notes: Optional[str] = None


class InventoryCheckRequest(BaseModel):
    actual_quantity: float
    reason: Optional[str] = None
    handler: Optional[str] = None
    notes: Optional[str] = None


class AdjustStockRequest(BaseModel):
    new_quantity: float
    reason: Optional[str] = None
    handler: Optional[str] = None
    batch_id: Optional[int] = None
    notes: Optional[str] = None


class InventoryHistoryResponse(BaseModel):
    id: int
    inventory_item_id: int
    operation_type: OperationTypeEnum
    quantity_change: float
    quantity_after: float
    reason: Optional[str]
    handler: Optional[str]
    batch_id: Optional[int]
    unit_cost: Optional[float]
    total_cost: Optional[float]
    is_abnormal: bool
    approval_status: ApprovalStatusEnum
    notes: Optional[str]
    item_name: Optional[str] = None
    item_unit: Optional[str] = None
    batch_number: Optional[str] = None
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class InventoryHistoryListResponse(BaseModel):
    items: list[InventoryHistoryResponse]
    total: int


class ApprovalRequest(BaseModel):
    approval_status: ApprovalStatusEnum
    notes: Optional[str] = None


class FifoCostResponse(BaseModel):
    inventory_item_id: int
    item_name: str
    current_quantity: float
    unit: str
    weighted_avg_cost: Optional[float]
    total_value: Optional[float]
    cost_batches: list[dict]


class InventoryCheckResponse(BaseModel):
    id: int
    inventory_item_id: int
    operation_type: OperationTypeEnum
    quantity_change: float
    quantity_after: float
    is_abnormal: bool
    approval_status: ApprovalStatusEnum
    created_at: Optional[datetime]

    class Config:
        from_attributes = True

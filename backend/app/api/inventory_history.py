from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import User, RoleEnum, ApprovalStatusEnum
from app.schemas.inventory_history import (
    StockOperationRequest,
    InventoryCheckRequest,
    AdjustStockRequest,
    InventoryHistoryResponse,
    InventoryHistoryListResponse,
    ApprovalRequest,
    FifoCostResponse,
    InventoryCheckResponse,
)
from app.services import inventory_history_service

router = APIRouter(prefix="/api/inventory", tags=["inventory-history"])


@router.get("/history/list", response_model=InventoryHistoryListResponse)
def list_history(
    item_id: Optional[int] = None,
    operation_type: Optional[str] = None,
    handler: Optional[str] = None,
    is_abnormal: Optional[bool] = None,
    approval_status: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.brewery_id:
        return InventoryHistoryListResponse(items=[], total=0)
    result = inventory_history_service.get_history(
        db, current_user.brewery_id,
        item_id=item_id,
        operation_type=operation_type,
        handler=handler,
        is_abnormal=is_abnormal,
        approval_status=approval_status,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )
    return InventoryHistoryListResponse(items=result["items"], total=result["total"])


@router.put("/history/{history_id}/approve", response_model=InventoryHistoryResponse)
def approve_history_record(
    history_id: int,
    body: ApprovalRequest,
    current_user: User = Depends(require_role(RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if body.approval_status not in (ApprovalStatusEnum.approved, ApprovalStatusEnum.rejected):
        raise HTTPException(status_code=400, detail="审批状态只能为 approved 或 rejected")
    result = inventory_history_service.approve_history(db, history_id, body.approval_status, body.notes)
    if not result:
        raise HTTPException(status_code=404, detail="记录不存在或非待审批状态")
    return _to_response(db, result)


@router.post("/{item_id}/stock-in", response_model=InventoryHistoryResponse)
def stock_in(
    item_id: int,
    body: StockOperationRequest,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if body.quantity <= 0:
        raise HTTPException(status_code=400, detail="入库数量必须大于0")
    result = inventory_history_service.stock_in(db, item_id, body, current_user.username)
    if not result:
        raise HTTPException(status_code=404, detail="原料不存在")
    return _to_response(db, result)


@router.post("/{item_id}/stock-out", response_model=InventoryHistoryResponse)
def stock_out(
    item_id: int,
    body: StockOperationRequest,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if body.quantity <= 0:
        raise HTTPException(status_code=400, detail="出库数量必须大于0")
    result = inventory_history_service.stock_out(db, item_id, body, current_user.username)
    if result is None:
        raise HTTPException(status_code=400, detail="原料不存在或库存不足")
    return _to_response(db, result)


@router.post("/{item_id}/adjust", response_model=InventoryHistoryResponse)
def adjust_stock(
    item_id: int,
    body: AdjustStockRequest,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if body.new_quantity < 0:
        raise HTTPException(status_code=400, detail="调整后数量不能为负")
    result = inventory_history_service.adjust_stock_with_history(
        db, item_id, body.new_quantity,
        reason=body.reason,
        handler_name=body.handler or current_user.username,
        batch_id=body.batch_id,
        notes=body.notes,
    )
    if not result:
        raise HTTPException(status_code=404, detail="原料不存在")
    return _to_response(db, result)


@router.post("/{item_id}/check", response_model=InventoryCheckResponse)
def inventory_check(
    item_id: int,
    body: InventoryCheckRequest,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if body.actual_quantity < 0:
        raise HTTPException(status_code=400, detail="实际数量不能为负")
    result = inventory_history_service.inventory_check(db, item_id, body, current_user.username)
    if not result:
        raise HTTPException(status_code=404, detail="原料不存在")
    return InventoryCheckResponse(
        id=result.id,
        inventory_item_id=result.inventory_item_id,
        operation_type=result.operation_type,
        quantity_change=result.quantity_change,
        quantity_after=result.quantity_after,
        is_abnormal=result.is_abnormal,
        approval_status=result.approval_status,
        created_at=result.created_at,
    )


@router.get("/{item_id}/fifo-cost", response_model=FifoCostResponse)
def get_fifo_cost(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = inventory_history_service.get_fifo_cost(db, item_id)
    if not result:
        raise HTTPException(status_code=404, detail="原料不存在")
    return result


def _to_response(db, r):
    from app.models import InventoryItem, Batch
    item = db.query(InventoryItem).filter(InventoryItem.id == r.inventory_item_id).first()
    batch = db.query(Batch).filter(Batch.id == r.batch_id).first() if r.batch_id else None
    return InventoryHistoryResponse(
        id=r.id,
        inventory_item_id=r.inventory_item_id,
        operation_type=r.operation_type,
        quantity_change=r.quantity_change,
        quantity_after=r.quantity_after,
        reason=r.reason,
        handler=r.handler,
        batch_id=r.batch_id,
        unit_cost=r.unit_cost,
        total_cost=r.total_cost,
        is_abnormal=r.is_abnormal,
        approval_status=r.approval_status,
        notes=r.notes,
        item_name=item.name if item else None,
        item_unit=item.unit if item else None,
        batch_number=batch.batch_number if batch else None,
        created_at=r.created_at,
    )

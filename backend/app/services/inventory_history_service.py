from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models import (
    InventoryItem, InventoryHistory, InventoryCostBatch,
    OperationTypeEnum, ApprovalStatusEnum, Batch,
)
from app.schemas.inventory_history import (
    StockOperationRequest, InventoryCheckRequest,
    InventoryHistoryResponse, FifoCostResponse,
)


ABNORMAL_THRESHOLD_RATIO = 0.5
ABNORMAL_ABSOLUTE_THRESHOLD = 50.0


def _detect_abnormal(item: InventoryItem, quantity_change: float, operation_type: OperationTypeEnum) -> bool:
    if operation_type == OperationTypeEnum.stock_out:
        if item.min_stock and item.min_stock > 0:
            ratio = abs(quantity_change) / item.min_stock
            if ratio > ABNORMAL_THRESHOLD_RATIO:
                return True
        if abs(quantity_change) > ABNORMAL_ABSOLUTE_THRESHOLD:
            return True
    if operation_type == OperationTypeEnum.adjust:
        if abs(quantity_change) > ABNORMAL_ABSOLUTE_THRESHOLD:
            return True
    if operation_type == OperationTypeEnum.check:
        if item.quantity > 0 and abs(quantity_change) / item.quantity > 0.3:
            return True
        if abs(quantity_change) > ABNORMAL_ABSOLUTE_THRESHOLD:
            return True
    return False


def stock_in(db: Session, item_id: int, data: StockOperationRequest, handler_name: str = None) -> InventoryHistory:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None

    old_qty = item.quantity
    new_qty = old_qty + data.quantity
    item.quantity = new_qty
    item.updated_at = datetime.utcnow()

    unit_cost = data.unit_cost or 0.0
    total_cost = unit_cost * data.quantity

    is_abnormal = _detect_abnormal(item, data.quantity, OperationTypeEnum.stock_in)

    history = InventoryHistory(
        inventory_item_id=item_id,
        operation_type=OperationTypeEnum.stock_in,
        quantity_change=data.quantity,
        quantity_after=new_qty,
        reason=data.reason,
        handler=data.handler or handler_name,
        batch_id=data.batch_id,
        unit_cost=unit_cost,
        total_cost=total_cost,
        is_abnormal=is_abnormal,
        approval_status=ApprovalStatusEnum.none,
        notes=data.notes,
    )
    db.add(history)

    if unit_cost > 0:
        cost_batch = InventoryCostBatch(
            inventory_item_id=item_id,
            quantity_remaining=data.quantity,
            unit_cost=unit_cost,
            received_at=datetime.utcnow(),
        )
        db.add(cost_batch)

    db.commit()
    db.refresh(history)
    return history


def stock_out(db: Session, item_id: int, data: StockOperationRequest, handler_name: str = None) -> InventoryHistory:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None

    old_qty = item.quantity
    new_qty = old_qty - data.quantity
    if new_qty < 0:
        return None

    item.quantity = new_qty
    item.updated_at = datetime.utcnow()

    is_abnormal = _detect_abnormal(item, data.quantity, OperationTypeEnum.stock_out)

    fifo_unit_cost, fifo_total_cost = _fifo_cost_for_out(db, item_id, data.quantity)
    if data.unit_cost:
        fifo_unit_cost = data.unit_cost
        fifo_total_cost = data.unit_cost * data.quantity

    approval_status = ApprovalStatusEnum.pending if is_abnormal else ApprovalStatusEnum.none

    history = InventoryHistory(
        inventory_item_id=item_id,
        operation_type=OperationTypeEnum.stock_out,
        quantity_change=-data.quantity,
        quantity_after=new_qty,
        reason=data.reason,
        handler=data.handler or handler_name,
        batch_id=data.batch_id,
        unit_cost=fifo_unit_cost,
        total_cost=fifo_total_cost,
        is_abnormal=is_abnormal,
        approval_status=approval_status,
        notes=data.notes,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def inventory_check(db: Session, item_id: int, data: InventoryCheckRequest, handler_name: str = None) -> InventoryHistory:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None

    old_qty = item.quantity
    actual_qty = data.actual_quantity
    change = actual_qty - old_qty

    item.quantity = actual_qty
    item.updated_at = datetime.utcnow()

    is_abnormal = _detect_abnormal(item, change, OperationTypeEnum.check)
    approval_status = ApprovalStatusEnum.pending if is_abnormal else ApprovalStatusEnum.none

    history = InventoryHistory(
        inventory_item_id=item_id,
        operation_type=OperationTypeEnum.check,
        quantity_change=change,
        quantity_after=actual_qty,
        reason=data.reason or f"盘点调整：系统 {old_qty} → 实际 {actual_qty}",
        handler=data.handler or handler_name,
        unit_cost=None,
        total_cost=None,
        is_abnormal=is_abnormal,
        approval_status=approval_status,
        notes=data.notes,
    )
    db.add(history)

    if change > 0:
        cost_batch = InventoryCostBatch(
            inventory_item_id=item_id,
            quantity_remaining=change,
            unit_cost=0.0,
            received_at=datetime.utcnow(),
        )
        db.add(cost_batch)
    elif change < 0:
        _fifo_cost_for_out(db, item_id, abs(change))

    db.commit()
    db.refresh(history)
    return history


def _fifo_cost_for_out(db: Session, item_id: int, quantity: float):
    cost_batches = db.query(InventoryCostBatch).filter(
        InventoryCostBatch.inventory_item_id == item_id,
        InventoryCostBatch.quantity_remaining > 0,
    ).order_by(InventoryCostBatch.received_at.asc()).all()

    remaining = quantity
    total_cost = 0.0
    weighted_unit_cost = 0.0

    for cb in cost_batches:
        if remaining <= 0:
            break
        consumed = min(remaining, cb.quantity_remaining)
        total_cost += consumed * cb.unit_cost
        cb.quantity_remaining -= consumed
        remaining -= consumed

    if quantity > 0:
        weighted_unit_cost = total_cost / quantity

    db.commit()
    return weighted_unit_cost, total_cost


def get_fifo_cost(db: Session, item_id: int) -> Optional[FifoCostResponse]:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None

    cost_batches = db.query(InventoryCostBatch).filter(
        InventoryCostBatch.inventory_item_id == item_id,
        InventoryCostBatch.quantity_remaining > 0,
    ).order_by(InventoryCostBatch.received_at.asc()).all()

    total_value = sum(cb.quantity_remaining * cb.unit_cost for cb in cost_batches)
    total_remaining = sum(cb.quantity_remaining for cb in cost_batches)
    weighted_avg = total_value / total_remaining if total_remaining > 0 else 0.0

    batch_list = [
        {
            "id": cb.id,
            "quantity_remaining": cb.quantity_remaining,
            "unit_cost": cb.unit_cost,
            "received_at": cb.received_at.isoformat() if cb.received_at else None,
        }
        for cb in cost_batches
    ]

    return FifoCostResponse(
        inventory_item_id=item_id,
        item_name=item.name,
        current_quantity=item.quantity,
        unit=item.unit,
        weighted_avg_cost=round(weighted_avg, 2),
        total_value=round(total_value, 2),
        cost_batches=batch_list,
    )


def get_history(
    db: Session,
    brewery_id: int,
    item_id: Optional[int] = None,
    operation_type: Optional[str] = None,
    handler: Optional[str] = None,
    is_abnormal: Optional[bool] = None,
    approval_status: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    query = db.query(InventoryHistory).join(
        InventoryItem, InventoryHistory.inventory_item_id == InventoryItem.id
    ).filter(InventoryItem.brewery_id == brewery_id)

    if item_id:
        query = query.filter(InventoryHistory.inventory_item_id == item_id)
    if operation_type:
        try:
            op_enum = OperationTypeEnum(operation_type)
            query = query.filter(InventoryHistory.operation_type == op_enum)
        except ValueError:
            pass
    if handler:
        query = query.filter(InventoryHistory.handler.like(f"%{handler}%"))
    if is_abnormal is not None:
        query = query.filter(InventoryHistory.is_abnormal == is_abnormal)
    if approval_status:
        try:
            status_enum = ApprovalStatusEnum(approval_status)
            query = query.filter(InventoryHistory.approval_status == status_enum)
        except ValueError:
            pass
    if start_date:
        query = query.filter(InventoryHistory.created_at >= start_date)
    if end_date:
        query = query.filter(InventoryHistory.created_at <= end_date)

    total = query.count()
    records = query.order_by(InventoryHistory.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in records:
        item = db.query(InventoryItem).filter(InventoryItem.id == r.inventory_item_id).first()
        batch = db.query(Batch).filter(Batch.id == r.batch_id).first() if r.batch_id else None
        items.append(InventoryHistoryResponse(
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
        ))

    return {"items": items, "total": total}


def approve_history(db: Session, history_id: int, approval_status: ApprovalStatusEnum, notes: Optional[str] = None) -> Optional[InventoryHistory]:
    record = db.query(InventoryHistory).filter(InventoryHistory.id == history_id).first()
    if not record:
        return None
    if record.approval_status != ApprovalStatusEnum.pending:
        return None

    record.approval_status = approval_status
    if notes:
        existing = record.notes or ""
        record.notes = f"{existing}\n审批备注：{notes}".strip()
    db.commit()
    db.refresh(record)
    return record


def adjust_stock_with_history(db: Session, item_id: int, new_qty: float, reason: str = None, handler_name: str = None, batch_id: int = None, notes: str = None) -> InventoryHistory:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None

    old_qty = item.quantity
    change = new_qty - old_qty
    item.quantity = new_qty
    item.updated_at = datetime.utcnow()

    is_abnormal = _detect_abnormal(item, change, OperationTypeEnum.adjust)
    approval_status = ApprovalStatusEnum.pending if is_abnormal else ApprovalStatusEnum.none

    history = InventoryHistory(
        inventory_item_id=item_id,
        operation_type=OperationTypeEnum.adjust,
        quantity_change=change,
        quantity_after=new_qty,
        reason=reason or "手动调整",
        handler=handler_name,
        batch_id=batch_id,
        is_abnormal=is_abnormal,
        approval_status=approval_status,
        notes=notes,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history

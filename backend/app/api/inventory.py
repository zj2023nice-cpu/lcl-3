from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import InventoryItem, InventoryTypeEnum, User, RoleEnum
from app.schemas.inventory import (
    InventoryItemCreate, InventoryItemUpdate, InventoryItemResponse, StockAlertResponse,
    InventoryListResponse,
)
from app.services import inventory_service

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


@router.post("/", response_model=InventoryItemResponse)
def create_item(
    body: InventoryItemCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if not current_user.brewery_id:
        raise HTTPException(status_code=400, detail="User is not assigned to a brewery")
    item = inventory_service.create_item(db, body, current_user.brewery_id)
    return InventoryItemResponse(
        id=item.id,
        brewery_id=item.brewery_id,
        type=item.type,
        name=item.name,
        quantity=item.quantity,
        unit=item.unit,
        potential_yield=item.potential_yield,
        default_aa=item.default_aa,
        harvest_year=item.harvest_year,
        storage_temp=item.storage_temp,
        opened_date=item.opened_date,
        expiry_date=item.expiry_date,
        min_stock=item.min_stock,
        current_aa=inventory_service.get_adjusted_aa(item),
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@router.get("/", response_model=InventoryListResponse)
def list_items(
    type: Optional[str] = None,
    name: Optional[str] = None,
    low_stock: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.brewery_id:
        return InventoryListResponse(items=[], total=0)
    query = db.query(InventoryItem).filter(InventoryItem.brewery_id == current_user.brewery_id)
    if type:
        try:
            type_enum = InventoryTypeEnum(type)
            query = query.filter(InventoryItem.type == type_enum)
        except ValueError:
            pass
    if name:
        query = query.filter(InventoryItem.name.like(f"%{name}%"))
    if low_stock:
        query = query.filter(
            InventoryItem.min_stock.isnot(None),
            InventoryItem.quantity < InventoryItem.min_stock,
        )
    total = query.count()
    items = query.order_by(InventoryItem.name).offset((page - 1) * page_size).limit(page_size).all()
    return InventoryListResponse(
        items=[
            InventoryItemResponse(
                id=item.id,
                brewery_id=item.brewery_id,
                type=item.type,
                name=item.name,
                quantity=item.quantity,
                unit=item.unit,
                potential_yield=item.potential_yield,
                default_aa=item.default_aa,
                harvest_year=item.harvest_year,
                storage_temp=item.storage_temp,
                opened_date=item.opened_date,
                expiry_date=item.expiry_date,
                min_stock=item.min_stock,
                current_aa=inventory_service.get_adjusted_aa(item),
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ],
        total=total,
    )


@router.get("/alerts", response_model=list[StockAlertResponse])
def get_stock_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.brewery_id:
        return []
    return inventory_service.check_stock_alerts(db, current_user.brewery_id)


@router.get("/{item_id}", response_model=InventoryItemResponse)
def get_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != item.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return InventoryItemResponse(
        id=item.id,
        brewery_id=item.brewery_id,
        type=item.type,
        name=item.name,
        quantity=item.quantity,
        unit=item.unit,
        potential_yield=item.potential_yield,
        default_aa=item.default_aa,
        harvest_year=item.harvest_year,
        storage_temp=item.storage_temp,
        opened_date=item.opened_date,
        expiry_date=item.expiry_date,
        min_stock=item.min_stock,
        current_aa=inventory_service.get_adjusted_aa(item),
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@router.put("/{item_id}", response_model=InventoryItemResponse)
def update_item(
    item_id: int,
    body: InventoryItemUpdate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != item.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    item = inventory_service.update_item(db, item_id, body)
    return InventoryItemResponse(
        id=item.id,
        brewery_id=item.brewery_id,
        type=item.type,
        name=item.name,
        quantity=item.quantity,
        unit=item.unit,
        potential_yield=item.potential_yield,
        default_aa=item.default_aa,
        harvest_year=item.harvest_year,
        storage_temp=item.storage_temp,
        opened_date=item.opened_date,
        expiry_date=item.expiry_date,
        min_stock=item.min_stock,
        current_aa=inventory_service.get_adjusted_aa(item),
        created_at=item.created_at,
        updated_at=item.updated_at,
    )

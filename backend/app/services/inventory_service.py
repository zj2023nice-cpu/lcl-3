from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models import InventoryItem, Batch, RecipeVersion, MaltBillItem, HopScheduleItem, InventoryTypeEnum
from app.schemas.inventory import InventoryItemCreate, InventoryItemUpdate, StockAlertResponse


def create_item(db: Session, data: InventoryItemCreate, brewery_id: int) -> InventoryItem:
    item = InventoryItem(
        brewery_id=brewery_id,
        type=data.type,
        name=data.name,
        quantity=data.quantity,
        unit=data.unit,
        potential_yield=data.potential_yield,
        default_aa=data.default_aa,
        harvest_year=data.harvest_year,
        storage_temp=data.storage_temp,
        opened_date=data.opened_date,
        expiry_date=data.expiry_date,
        min_stock=data.min_stock,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(db: Session, item_id: int, data: InventoryItemUpdate) -> Optional[InventoryItem]:
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        return None
    for field in ['type', 'name', 'quantity', 'unit', 'potential_yield', 'default_aa',
                   'harvest_year', 'storage_temp', 'opened_date', 'expiry_date', 'min_stock']:
        val = getattr(data, field, None)
        if val is not None:
            setattr(item, field, val)
    db.commit()
    db.refresh(item)
    return item


def get_adjusted_aa(item: InventoryItem) -> float:
    if item.default_aa is None:
        return 0.0
    if item.type != InventoryTypeEnum.hop:
        return item.default_aa
    reference_date = item.opened_date or item.created_at
    if reference_date is None:
        return item.default_aa
    if isinstance(reference_date, datetime):
        months_stored = (datetime.utcnow() - reference_date).days / 30.0
    else:
        months_stored = (datetime.utcnow().date() - reference_date).days / 30.0
    if item.storage_temp is not None and item.storage_temp < 0:
        decay_rate = 0.05
    else:
        decay_rate = 0.15
    adjusted = item.default_aa * (1 - decay_rate * months_stored)
    return max(0.0, adjusted)


def check_stock_alerts(db: Session, brewery_id: int) -> List[StockAlertResponse]:
    items = db.query(InventoryItem).filter(
        InventoryItem.brewery_id == brewery_id,
        InventoryItem.min_stock.isnot(None),
    ).all()
    alerts = []
    for item in items:
        if item.quantity < item.min_stock:
            alerts.append(StockAlertResponse(
                item_id=item.id,
                name=item.name,
                quantity=item.quantity,
                unit=item.unit,
                min_stock=item.min_stock,
                type=item.type,
            ))
    return alerts


def deduct_for_batch(db: Session, batch_id: int) -> bool:
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        return False
    version = db.query(RecipeVersion).filter(RecipeVersion.id == batch.recipe_version_id).first()
    if not version:
        return False
    for malt in version.malt_bill:
        item = db.query(InventoryItem).filter(InventoryItem.id == malt.inventory_item_id).first()
        if item:
            item.quantity = max(0, item.quantity - malt.weight_kg)
    for hop in version.hop_schedule:
        item = db.query(InventoryItem).filter(InventoryItem.id == hop.inventory_item_id).first()
        if item:
            item.quantity = max(0, item.quantity - hop.weight_g / 1000.0)
    db.commit()
    return True

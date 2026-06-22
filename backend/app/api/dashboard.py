from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, extract
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import (
    Batch, BatchStatusEnum, BrewLogEntry, BrewStageEnum,
    InventoryItem, Recipe, RecipeVersion, TastingNote, User, RoleEnum,
)
from app.services import batch_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    twelve_months_ago = datetime.utcnow() - timedelta(days=365)
    query = db.query(Batch).filter(Batch.created_at >= twelve_months_ago)
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.join(Batch.recipe_version).join(
            RecipeVersion.recipe
        ).filter(Recipe.brewery_id == current_user.brewery_id)
    batches = query.all()
    total = len(batches)
    completed = [b for b in batches if b.status == BatchStatusEnum.completed]
    success_count = 0
    for b in completed:
        result = batch_service.calculate_batch_metrics(db, b.id)
        if result.actual_abv is not None:
            success_count += 1
    success_rate = round(success_count / total * 100, 1) if total > 0 else 0.0

    monthly = []
    for i in range(12):
        month_date = datetime.utcnow().replace(day=1) - timedelta(days=i * 30)
        year = month_date.year
        month = month_date.month
        month_batches = [
            b for b in batches
            if b.created_at and b.created_at.year == year and b.created_at.month == month
        ]
        month_completed = [b for b in month_batches if b.status == BatchStatusEnum.completed]
        month_success = 0
        for b in month_completed:
            result = batch_service.calculate_batch_metrics(db, b.id)
            if result.actual_abv is not None:
                month_success += 1
        month_rate = round(month_success / len(month_batches) * 100, 1) if month_batches else 0.0
        monthly.append({
            "year": year,
            "month": month,
            "label": f"{year}-{month:02d}",
            "total": len(month_batches),
            "success_count": month_success,
            "success_rate": month_rate,
        })
    monthly.reverse()

    active = len([b for b in batches if b.status in (BatchStatusEnum.fermenting, BatchStatusEnum.conditioning, BatchStatusEnum.boiling, BatchStatusEnum.mashing)])
    stalled_count = 0
    for b in batches:
        if b.status in (BatchStatusEnum.fermenting, BatchStatusEnum.conditioning) and batch_service.detect_stalled_fermentation(db, b.id):
            stalled_count += 1

    return {
        "total": total,
        "success_rate": success_rate,
        "active_count": active,
        "stalled_count": stalled_count,
        "monthly": monthly,
    }


@router.get("/consumption")
def get_consumption(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    twelve_months_ago = datetime.utcnow() - timedelta(days=365)
    query = db.query(InventoryItem)
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.filter(InventoryItem.brewery_id == current_user.brewery_id)
    items = query.all()
    consumption_by_type = {}
    for item in items:
        type_key = item.type.value if item.type else "other"
        if type_key not in consumption_by_type:
            consumption_by_type[type_key] = {"type": type_key, "total_quantity": 0.0, "unit": item.unit}
        consumption_by_type[type_key]["total_quantity"] += item.quantity
    return list(consumption_by_type.values())


@router.get("/top-recipes")
def get_top_recipes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(
        Recipe.id, Recipe.name, func.count(Batch.id).label("batch_count")
    ).join(RecipeVersion, RecipeVersion.recipe_id == Recipe.id).join(
        Batch, Batch.recipe_version_id == RecipeVersion.id
    )
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.filter(Recipe.brewery_id == current_user.brewery_id)
    query = query.group_by(Recipe.id, Recipe.name).order_by(
        func.count(Batch.id).desc()
    ).limit(10)
    results = query.all()
    return [
        {"recipe_id": r.id, "recipe_name": r.name, "batch_count": r.batch_count}
        for r in results
    ]


@router.get("/stalled-batches")
def get_stalled_batches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Batch).filter(
        Batch.status.in_([BatchStatusEnum.fermenting, BatchStatusEnum.conditioning])
    )
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.join(Batch.recipe_version).join(
            RecipeVersion.recipe
        ).filter(Recipe.brewery_id == current_user.brewery_id)
    batches = query.all()
    stalled = []
    for b in batches:
        if batch_service.detect_stalled_fermentation(db, b.id):
            recipe_name = None
            if b.recipe_version:
                recipe = db.query(Recipe).filter(Recipe.id == b.recipe_version.recipe_id).first()
                if recipe:
                    recipe_name = recipe.name
            stalled.append({
                "id": b.id,
                "batch_number": b.batch_number,
                "status": b.status.value,
                "recipe_name": recipe_name,
                "created_at": b.created_at,
            })
    return stalled

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import Batch, RecipeVersion, Recipe, User, RoleEnum, BrewLogEntry, AuditLog, BatchStatusEnum
from app.schemas.batch import (
    BatchCreate, BatchUpdate, BatchResponse, BatchDetailResponse,
    BrewLogEntryCreate, BrewLogEntryResponse, FermentationCurve, BatchCalculation,
    BatchListResponse,
)
from app.services import batch_service

router = APIRouter(prefix="/api/batches", tags=["batches"])


@router.post("/", response_model=BatchResponse)
def create_batch(
    body: BatchCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = batch_service.create_batch(db, body, current_user)
    recipe_name = None
    rv = db.query(RecipeVersion).options(joinedload(RecipeVersion.recipe)).filter(RecipeVersion.id == batch.recipe_version_id).first()
    if rv and rv.recipe:
        recipe_name = rv.recipe.name
    return BatchResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value,
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=recipe_name,
    )


@router.post("/{batch_id}/copy", response_model=BatchResponse)
def copy_batch(
    batch_id: int,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = batch_service.copy_batch(db, batch_id, current_user)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    recipe_name = None
    rv = db.query(RecipeVersion).options(joinedload(RecipeVersion.recipe)).filter(RecipeVersion.id == batch.recipe_version_id).first()
    if rv and rv.recipe:
        recipe_name = rv.recipe.name
    return BatchResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value,
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=recipe_name,
    )


@router.get("/", response_model=BatchListResponse)
def list_batches(
    status: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Batch).options(
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe)
    )
    if current_user.role != RoleEnum.super_admin:
        if not current_user.brewery_id:
            return BatchListResponse(items=[], total=0)
        query = query.join(Batch.recipe_version).join(RecipeVersion.recipe).filter(Recipe.brewery_id == current_user.brewery_id)
    if status:
        try:
            status_enum = BatchStatusEnum(status)
            query = query.filter(Batch.status == status_enum)
        except ValueError:
            pass
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Batch.created_at >= start_dt)
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            query = query.filter(Batch.created_at <= end_dt)
        except ValueError:
            pass
    total = query.count()
    batches = query.order_by(Batch.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [
        BatchResponse(
            id=b.id,
            recipe_version_id=b.recipe_version_id,
            batch_number=b.batch_number,
            target_volume_liters=b.target_volume_liters,
            status=b.status.value if b.status else "planned",
            assigned_to=b.assigned_to,
            notes=b.notes,
            created_at=b.created_at,
            updated_at=b.updated_at,
            recipe_name=b.recipe_version.recipe.name if b.recipe_version and b.recipe_version.recipe else None,
        )
        for b in batches
    ]
    return BatchListResponse(items=items, total=total)


@router.get("/{batch_id}", response_model=BatchDetailResponse)
def get_batch(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = batch_service.get_batch_with_logs(db, batch_id)
    if not result:
        raise HTTPException(status_code=404, detail="Batch not found")
    return result


@router.put("/{batch_id}", response_model=BatchResponse)
def update_batch(
    request: Request,
    batch_id: int,
    body: BatchUpdate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).options(
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe)
    ).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if body.status is not None:
        batch = batch_service.update_batch_status(db, batch_id, body.status, current_user, request.client.host)
        batch = db.query(Batch).options(
            joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe)
        ).filter(Batch.id == batch_id).first()
    changed = False
    if body.assigned_to is not None:
        batch.assigned_to = body.assigned_to
        changed = True
    if body.notes is not None:
        batch.notes = body.notes
        changed = True
    if changed:
        db.commit()
        db.refresh(batch)
    return BatchResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value if batch.status else "planned",
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=batch.recipe_version.recipe.name if batch.recipe_version and batch.recipe_version.recipe else None,
    )


@router.post("/{batch_id}/logs", response_model=BrewLogEntryResponse)
def add_brew_log(
    request: Request,
    batch_id: int,
    body: BrewLogEntryCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin, RoleEnum.operator)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if current_user.role == RoleEnum.operator and batch.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Not assigned to this batch")
    entry = batch_service.add_brew_log(db, batch_id, body, current_user)
    return BrewLogEntryResponse.model_validate(entry)


@router.get("/{batch_id}/fermentation-curve", response_model=FermentationCurve)
def get_fermentation_curve(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return batch_service.get_fermentation_curve(db, batch_id)


@router.get("/{batch_id}/metrics", response_model=BatchCalculation)
def get_batch_metrics(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return batch_service.calculate_batch_metrics(db, batch_id)


@router.get("/{batch_id}/stalled-check")
def check_stalled(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    stalled = batch_service.detect_stalled_fermentation(db, batch_id)
    return {"batch_id": batch_id, "stalled": stalled}

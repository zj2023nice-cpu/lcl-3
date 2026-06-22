from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models import (
    Batch, BatchStatusEnum, BrewLogEntry, BrewStageEnum, AuditLog, RecipeVersion,
    Equipment, EquipmentStatusEnum,
)
from app.schemas.batch import (
    BatchCreate, BatchDetailResponse, BatchResponse, BrewLogEntryCreate,
    BrewLogEntryResponse, FermentationCurve, FermentationDataPoint, BatchCalculation,
)


def _generate_batch_number(db: Session) -> str:
    year = datetime.utcnow().year
    prefix = f"B-{year}-"
    last_batch = db.query(Batch).filter(
        Batch.batch_number.like(f"{prefix}%")
    ).order_by(Batch.id.desc()).first()
    next_num = 1
    if last_batch and last_batch.batch_number.startswith(prefix):
        try:
            next_num = int(last_batch.batch_number.split("-")[-1]) + 1
        except ValueError:
            next_num = 1
    return f"{prefix}{next_num:03d}"


def create_batch(db: Session, data: BatchCreate, user) -> Batch:
    batch_number = _generate_batch_number(db)

    scheduled_start = getattr(data, 'scheduled_start', None)
    scheduled_end = getattr(data, 'scheduled_end', None)
    equipment_id = getattr(data, 'equipment_id', None)

    if scheduled_start and not scheduled_end:
        rv = db.query(RecipeVersion).filter(
            RecipeVersion.id == data.recipe_version_id
        ).first()
        if rv:
            fermentation_days = rv.fermentation_days or 14
            conditioning_days = rv.conditioning_days or 7
            total_days = fermentation_days + conditioning_days
            scheduled_end = scheduled_start + timedelta(days=total_days) + timedelta(hours=4)

    batch = Batch(
        recipe_version_id=data.recipe_version_id,
        equipment_id=equipment_id,
        batch_number=batch_number,
        target_volume_liters=data.target_volume_liters,
        status=BatchStatusEnum.planned,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        assigned_to=data.assigned_to,
        notes=data.notes,
    )
    db.add(batch)
    db.flush()
    audit = AuditLog(
        user_id=user.id,
        action="create_batch",
        target_type="batch",
        target_id=batch.id,
        details={
            "batch_number": batch_number,
            "equipment_id": equipment_id,
            "scheduled_start": scheduled_start.isoformat() if scheduled_start else None,
            "scheduled_end": scheduled_end.isoformat() if scheduled_end else None,
        },
    )
    db.add(audit)
    db.commit()
    db.refresh(batch)
    return batch


def copy_batch(db: Session, source_batch_id: int, user) -> Optional[Batch]:
    source = db.query(Batch).filter(Batch.id == source_batch_id).first()
    if not source:
        return None
    batch_number = _generate_batch_number(db)
    new_batch = Batch(
        recipe_version_id=source.recipe_version_id,
        batch_number=batch_number,
        target_volume_liters=source.target_volume_liters,
        status=BatchStatusEnum.planned,
        assigned_to=source.assigned_to,
        notes=source.notes,
    )
    db.add(new_batch)
    db.flush()
    audit = AuditLog(
        user_id=user.id,
        action="copy_batch",
        target_type="batch",
        target_id=new_batch.id,
        details={
            "batch_number": batch_number,
            "source_batch_id": source_batch_id,
            "source_batch_number": source.batch_number,
        },
    )
    db.add(audit)
    db.commit()
    db.refresh(new_batch)
    return new_batch


def get_batch_with_logs(db: Session, batch_id: int) -> Optional[BatchDetailResponse]:
    batch = db.query(Batch).options(
        joinedload(Batch.log_entries),
        joinedload(Batch.tasting_notes),
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe),
    ).filter(Batch.id == batch_id).first()
    if not batch:
        return None
    recipe_name = None
    if batch.recipe_version and batch.recipe_version.recipe:
        recipe_name = batch.recipe_version.recipe.name
    brew_logs = [BrewLogEntryResponse.model_validate(entry) for entry in batch.log_entries]
    tasting_notes = []
    for note in batch.tasting_notes:
        tasting_notes.append({
            "id": note.id,
            "appearance": note.appearance,
            "aroma": note.aroma,
            "flavor": note.flavor,
            "mouthfeel": note.mouthfeel,
            "overall": note.overall,
            "comment": note.comment,
            "tasted_at": note.tasted_at,
            "created_by": note.created_by,
        })
    return BatchDetailResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value if batch.status else "planned",
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=recipe_name,
        brew_logs=brew_logs,
        tasting_notes=tasting_notes,
    )


def add_brew_log(db: Session, batch_id: int, entry_data: BrewLogEntryCreate, user) -> BrewLogEntry:
    entry = BrewLogEntry(
        batch_id=batch_id,
        stage=entry_data.stage,
        temperature=entry_data.temperature,
        gravity=entry_data.gravity,
        ph=entry_data.ph,
        notes=entry_data.notes,
        photo_url=entry_data.photo_url,
    )
    db.add(entry)
    db.flush()
    audit = AuditLog(
        user_id=user.id,
        action="add_brew_log",
        target_type="batch",
        target_id=batch_id,
        details={"stage": entry_data.stage.value},
    )
    db.add(audit)
    db.commit()
    db.refresh(entry)
    return entry


def update_batch_status(db: Session, batch_id: int, status: str, user, ip: Optional[str] = None) -> Optional[Batch]:
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        return None
    old_status = batch.status.value if batch.status else None
    batch.status = BatchStatusEnum(status)
    batch.updated_at = datetime.utcnow()
    audit = AuditLog(
        user_id=user.id,
        action="update_batch_status",
        target_type="batch",
        target_id=batch_id,
        details={"from": old_status, "to": status},
        ip_address=ip,
    )
    db.add(audit)
    db.commit()
    db.refresh(batch)
    return batch


def get_fermentation_curve(db: Session, batch_id: int) -> FermentationCurve:
    entries = db.query(BrewLogEntry).filter(
        BrewLogEntry.batch_id == batch_id,
        BrewLogEntry.stage.in_([BrewStageEnum.primary, BrewStageEnum.dry_hop]),
        BrewLogEntry.gravity.isnot(None),
    ).order_by(BrewLogEntry.timestamp).all()
    data_points = [
        FermentationDataPoint(date=e.timestamp, gravity=e.gravity)
        for e in entries
    ]
    return FermentationCurve(data_points=data_points)


def calculate_batch_metrics(db: Session, batch_id: int) -> BatchCalculation:
    batch = db.query(Batch).options(
        joinedload(Batch.log_entries),
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.malt_bill),
    ).filter(Batch.id == batch_id).first()
    if not batch:
        return BatchCalculation(mash_efficiency=None, actual_abv=None, actual_attenuation=None)
    og = None
    fg = None
    for entry in batch.log_entries:
        if entry.gravity is not None:
            if og is None or entry.gravity > og:
                og = entry.gravity
            if fg is None or entry.gravity < fg:
                fg = entry.gravity
    mash_efficiency = None
    if batch.recipe_version and batch.recipe_version.malt_bill and og and og > 1.0:
        theoretical_gravity = 0.0
        for malt in batch.recipe_version.malt_bill:
            potential = malt.potential_yield if malt.potential_yield else 0.0
            theoretical_gravity += malt.weight_kg * potential
        if theoretical_gravity > 0 and batch.target_volume_liters > 0:
            theoretical_og = 1.0 + theoretical_gravity * 0.75 / batch.target_volume_liters / 1000
            mash_efficiency = (og - 1.0) / (theoretical_og - 1.0) if (theoretical_og - 1.0) > 0 else None
    actual_abv = None
    if og and fg and og > fg:
        actual_abv = (og - fg) * 131.25
    actual_attenuation = None
    if og and fg and (og - 1.0) > 0:
        actual_attenuation = (og - fg) / (og - 1.0)
    return BatchCalculation(
        mash_efficiency=round(mash_efficiency, 4) if mash_efficiency is not None else None,
        actual_abv=round(actual_abv, 2) if actual_abv is not None else None,
        actual_attenuation=round(actual_attenuation, 4) if actual_attenuation is not None else None,
    )


def detect_stalled_fermentation(db: Session, batch_id: int) -> bool:
    entries = db.query(BrewLogEntry).filter(
        BrewLogEntry.batch_id == batch_id,
        BrewLogEntry.stage.in_([BrewStageEnum.primary, BrewStageEnum.dry_hop]),
        BrewLogEntry.gravity.isnot(None),
    ).order_by(BrewLogEntry.timestamp.desc()).limit(5).all()
    if len(entries) < 2:
        return False
    latest = entries[0]
    threshold = latest.timestamp - timedelta(days=3)
    old_entries = [e for e in entries if e.timestamp <= threshold]
    if not old_entries:
        return False
    old_gravity = old_entries[0].gravity
    latest_gravity = latest.gravity
    return abs(latest_gravity - old_gravity) < 0.001

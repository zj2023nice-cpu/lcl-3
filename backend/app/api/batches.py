import os
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.config import settings
from app.models import (
    Batch, RecipeVersion, Recipe, User, RoleEnum, BrewLogEntry, AuditLog,
    BatchStatusEnum, BrewPhoto, GravityReading, OcrStatusEnum,
    Equipment, EquipmentTypeEnum, EquipmentStatusEnum,
)
from app.schemas.batch import (
    BatchCreate, BatchUpdate, BatchResponse, BatchDetailResponse,
    BrewLogEntryCreate, BrewLogEntryResponse, FermentationCurve, BatchCalculation,
    BatchListResponse, BrewPhotoResponse, GravityReadingResponse,
    GravityReadingUpdate, PhotoUploadResponse, OcrResultResponse, OcrStatusResponse,
)
from app.schemas.scheduling import (
    ScheduleCheckRequest, ScheduleRecommendation, GanttChartData,
    CapacityForecast, EquipmentScheduleResponse, BatchScheduleUpdate,
)
from app.services import batch_service, scheduling_service
from app.utils.file_upload import process_multiple_photos, process_brew_photo
from app.utils.image_processor import perform_ocr, get_ocr_status, is_ocr_available

router = APIRouter(prefix="/api/batches", tags=["batches"])


@router.get("/ocr/status", response_model=OcrStatusResponse)
def get_ocr_capability_status(
    current_user: User = Depends(get_current_user),
):
    return OcrStatusResponse(**get_ocr_status())


def _photo_to_response(photo: BrewPhoto) -> BrewPhotoResponse:
    readings = [
        GravityReadingResponse.model_validate(r)
        for r in (photo.gravity_readings or [])
    ]
    return BrewPhotoResponse(
        id=photo.id,
        batch_id=photo.batch_id,
        log_entry_id=photo.log_entry_id,
        original_filename=photo.original_filename,
        stored_filename=photo.stored_filename,
        file_path=photo.file_path,
        thumbnail_path=photo.thumbnail_path,
        file_size=photo.file_size,
        compressed_size=photo.compressed_size,
        width=photo.width,
        height=photo.height,
        taken_at=photo.taken_at,
        uploader_id=photo.uploader_id,
        has_watermark=photo.has_watermark,
        ocr_status=photo.ocr_status.value if photo.ocr_status else None,
        created_at=photo.created_at,
        updated_at=photo.updated_at,
        gravity_readings=readings,
    )


def _log_entry_to_response(entry: BrewLogEntry) -> BrewLogEntryResponse:
    photos = [_photo_to_response(p) for p in (entry.photos or [])]
    return BrewLogEntryResponse(
        id=entry.id,
        batch_id=entry.batch_id,
        stage=entry.stage,
        timestamp=entry.timestamp,
        temperature=entry.temperature,
        gravity=entry.gravity,
        ph=entry.ph,
        notes=entry.notes,
        photo_url=entry.photo_url,
        photos=photos,
    )


@router.post("/", response_model=BatchResponse)
def create_batch(
    body: BatchCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = batch_service.create_batch(db, body, current_user)
    recipe_name = None
    equipment_name = None
    rv = db.query(RecipeVersion).options(joinedload(RecipeVersion.recipe)).filter(RecipeVersion.id == batch.recipe_version_id).first()
    if rv and rv.recipe:
        recipe_name = rv.recipe.name
    if batch.equipment:
        equipment_name = batch.equipment.name
    return BatchResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        equipment_id=batch.equipment_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value,
        scheduled_start=batch.scheduled_start,
        scheduled_end=batch.scheduled_end,
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=recipe_name,
        equipment_name=equipment_name,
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
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe),
        joinedload(Batch.equipment),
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
            equipment_id=b.equipment_id,
            batch_number=b.batch_number,
            target_volume_liters=b.target_volume_liters,
            status=b.status.value if b.status else "planned",
            scheduled_start=b.scheduled_start,
            scheduled_end=b.scheduled_end,
            assigned_to=b.assigned_to,
            notes=b.notes,
            created_at=b.created_at,
            updated_at=b.updated_at,
            recipe_name=b.recipe_version.recipe.name if b.recipe_version and b.recipe_version.recipe else None,
            equipment_name=b.equipment.name if b.equipment else None,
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
    photos_q = db.query(BrewPhoto).options(
        joinedload(BrewPhoto.gravity_readings),
    ).filter(BrewPhoto.batch_id == batch_id).order_by(BrewPhoto.taken_at.desc().nullslast(), BrewPhoto.created_at.desc()).all()
    photos_resp = [_photo_to_response(p) for p in photos_q]
    data = result.model_dump()
    data["photos"] = photos_resp
    if "brew_logs" in data:
        for i, log in enumerate(data["brew_logs"]):
            log_id = log["id"]
            log_photos = [p for p in photos_resp if p.log_entry_id == log_id]
            data["brew_logs"][i]["photos"] = log_photos
    return BatchDetailResponse(**data)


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
    if body.photo_ids:
        for pid in body.photo_ids:
            photo = db.query(BrewPhoto).filter(
                BrewPhoto.id == pid,
                BrewPhoto.batch_id == batch_id,
            ).first()
            if photo:
                photo.log_entry_id = entry.id
        db.commit()
    entry = db.query(BrewLogEntry).options(
        joinedload(BrewLogEntry.photos).joinedload(BrewPhoto.gravity_readings),
    ).filter(BrewLogEntry.id == entry.id).first()
    return _log_entry_to_response(entry)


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


@router.post("/{batch_id}/photos", response_model=PhotoUploadResponse)
async def upload_photos(
    batch_id: int,
    files: List[UploadFile] = File(...),
    apply_compression: bool = Form(True),
    apply_watermark: bool = Form(True),
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin, RoleEnum.operator)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if current_user.role == RoleEnum.operator and batch.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Not assigned to this batch")
    processed, failed = await process_multiple_photos(
        files, batch_id, apply_compression, apply_watermark,
    )
    photos_out = []
    for p in processed:
        photo = BrewPhoto(
            batch_id=batch_id,
            log_entry_id=None,
            original_filename=p["original_filename"],
            stored_filename=p["stored_filename"],
            file_path=p["file_path"],
            thumbnail_path=p["thumbnail_path"],
            file_size=p["file_size"],
            compressed_size=p["compressed_size"],
            width=p["width"],
            height=p["height"],
            taken_at=p["taken_at"],
            uploader_id=current_user.id,
            has_watermark=p["has_watermark"],
            ocr_status=OcrStatusEnum.pending,
        )
        db.add(photo)
        db.flush()
        db.refresh(photo)
        photos_out.append(_photo_to_response(photo))
    audit = AuditLog(
        user_id=current_user.id,
        action="upload_batch_photos",
        target_type="batch",
        target_id=batch_id,
        details={"count": len(processed), "failed": len(failed)},
    )
    db.add(audit)
    db.commit()
    return PhotoUploadResponse(photos=photos_out, failed=failed)


@router.get("/{batch_id}/photos", response_model=List[BrewPhotoResponse])
def list_batch_photos(
    batch_id: int,
    unassigned_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    query = db.query(BrewPhoto).options(
        joinedload(BrewPhoto.gravity_readings),
    ).filter(BrewPhoto.batch_id == batch_id)
    if unassigned_only:
        query = query.filter(BrewPhoto.log_entry_id.is_(None))
    photos = query.order_by(
        BrewPhoto.taken_at.asc().nullslast(),
        BrewPhoto.created_at.asc(),
    ).all()
    return [_photo_to_response(p) for p in photos]


@router.get("/{batch_id}/photos/{photo_id}", response_model=BrewPhotoResponse)
def get_photo(
    batch_id: int,
    photo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    photo = db.query(BrewPhoto).options(
        joinedload(BrewPhoto.gravity_readings),
    ).filter(
        BrewPhoto.id == photo_id,
        BrewPhoto.batch_id == batch_id,
    ).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    return _photo_to_response(photo)


@router.delete("/{batch_id}/photos/{photo_id}")
def delete_photo(
    batch_id: int,
    photo_id: int,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    photo = db.query(BrewPhoto).filter(
        BrewPhoto.id == photo_id,
        BrewPhoto.batch_id == batch_id,
    ).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    try:
        if photo.file_path:
            abs_path = photo.file_path.lstrip("/")
            full_path = os.path.join(".", abs_path)
            if os.path.exists(full_path):
                os.remove(full_path)
        if photo.thumbnail_path:
            abs_thumb = photo.thumbnail_path.lstrip("/")
            full_thumb = os.path.join(".", abs_thumb)
            if os.path.exists(full_thumb):
                os.remove(full_thumb)
    except Exception:
        pass
    db.delete(photo)
    audit = AuditLog(
        user_id=current_user.id,
        action="delete_batch_photo",
        target_type="batch",
        target_id=batch_id,
        details={"photo_id": photo_id},
    )
    db.add(audit)
    db.commit()
    return {"success": True}


@router.delete("/{batch_id}/photos")
def delete_batch_photos(
    batch_id: int,
    photo_ids: List[int] = Query(...),
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    photos = db.query(BrewPhoto).filter(
        BrewPhoto.id.in_(photo_ids),
        BrewPhoto.batch_id == batch_id,
    ).all()
    deleted_count = 0
    for photo in photos:
        try:
            if photo.file_path:
                abs_path = photo.file_path.lstrip("/")
                full_path = os.path.join(".", abs_path)
                if os.path.exists(full_path):
                    os.remove(full_path)
            if photo.thumbnail_path:
                abs_thumb = photo.thumbnail_path.lstrip("/")
                full_thumb = os.path.join(".", abs_thumb)
                if os.path.exists(full_thumb):
                    os.remove(full_thumb)
        except Exception:
            pass
        db.delete(photo)
        deleted_count += 1
    audit = AuditLog(
        user_id=current_user.id,
        action="delete_batch_photos_bulk",
        target_type="batch",
        target_id=batch_id,
        details={"photo_ids": photo_ids, "deleted_count": deleted_count},
    )
    db.add(audit)
    db.commit()
    return {"success": True, "deleted_count": deleted_count}


@router.post("/{batch_id}/photos/ocr", response_model=List[OcrResultResponse])
def run_ocr_on_photos(
    batch_id: int,
    photo_ids: Optional[List[int]] = None,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin, RoleEnum.operator)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    query = db.query(BrewPhoto).filter(BrewPhoto.batch_id == batch_id)
    if photo_ids:
        query = query.filter(BrewPhoto.id.in_(photo_ids))
    photos = query.all()
    if not photos:
        raise HTTPException(status_code=404, detail="No photos found")
    results = []
    for photo in photos:
        photo.ocr_status = OcrStatusEnum.processing
        db.flush()
        abs_path = photo.file_path.lstrip("/")
        full_path = os.path.join(".", abs_path)
        ocr_result = perform_ocr(full_path)
        if ocr_result.get("success"):
            photo.ocr_status = OcrStatusEnum.success
            reading = GravityReading(
                photo_id=photo.id,
                raw_text=ocr_result.get("raw_text"),
                extracted_gravity=ocr_result.get("gravity"),
                extracted_temperature=ocr_result.get("temperature"),
                extracted_ph=ocr_result.get("ph"),
                confidence=ocr_result.get("confidence", 0.0),
                is_corrected=False,
            )
            db.add(reading)
            db.flush()
            db.refresh(reading)
            results.append(OcrResultResponse(
                photo_id=photo.id,
                status="success",
                gravity_reading=GravityReadingResponse.model_validate(reading),
            ))
        else:
            photo.ocr_status = OcrStatusEnum.failed
            results.append(OcrResultResponse(
                photo_id=photo.id,
                status="failed",
                error=ocr_result.get("error", "OCR failed"),
                install_hint=ocr_result.get("install_hint"),
            ))
    audit = AuditLog(
        user_id=current_user.id,
        action="run_ocr_photos",
        target_type="batch",
        target_id=batch_id,
        details={"photo_ids": [p.id for p in photos], "success_count": len([r for r in results if r.status == "success"])},
    )
    db.add(audit)
    db.commit()
    return results


@router.post("/{batch_id}/photos/{photo_id}/ocr", response_model=OcrResultResponse)
def run_ocr_single_photo(
    batch_id: int,
    photo_id: int,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin, RoleEnum.operator)),
    db: Session = Depends(get_db),
):
    photo = db.query(BrewPhoto).filter(
        BrewPhoto.id == photo_id,
        BrewPhoto.batch_id == batch_id,
    ).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    photo.ocr_status = OcrStatusEnum.processing
    db.flush()
    abs_path = photo.file_path.lstrip("/")
    full_path = os.path.join(".", abs_path)
    ocr_result = perform_ocr(full_path)
    if ocr_result.get("success"):
        photo.ocr_status = OcrStatusEnum.success
        reading = GravityReading(
            photo_id=photo.id,
            raw_text=ocr_result.get("raw_text"),
            extracted_gravity=ocr_result.get("gravity"),
            extracted_temperature=ocr_result.get("temperature"),
            extracted_ph=ocr_result.get("ph"),
            confidence=ocr_result.get("confidence", 0.0),
            is_corrected=False,
        )
        db.add(reading)
        db.flush()
        db.refresh(reading)
        db.commit()
        return OcrResultResponse(
            photo_id=photo.id,
            status="success",
            gravity_reading=GravityReadingResponse.model_validate(reading),
        )
    else:
        photo.ocr_status = OcrStatusEnum.failed
        db.commit()
        return OcrResultResponse(
            photo_id=photo.id,
            status="failed",
            error=ocr_result.get("error", "OCR failed"),
            install_hint=ocr_result.get("install_hint"),
        )


@router.put("/{batch_id}/photos/{photo_id}/reading", response_model=GravityReadingResponse)
def correct_gravity_reading(
    batch_id: int,
    photo_id: int,
    body: GravityReadingUpdate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    photo = db.query(BrewPhoto).filter(
        BrewPhoto.id == photo_id,
        BrewPhoto.batch_id == batch_id,
    ).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    reading = db.query(GravityReading).filter(
        GravityReading.photo_id == photo_id,
    ).order_by(GravityReading.created_at.desc()).first()
    if not reading:
        reading = GravityReading(
            photo_id=photo_id,
            is_corrected=True,
            corrected_by=current_user.id,
            corrected_at=datetime.utcnow(),
        )
        db.add(reading)
    else:
        reading.is_corrected = True
        reading.corrected_by = current_user.id
        reading.corrected_at = datetime.utcnow()
    if body.extracted_gravity is not None:
        reading.extracted_gravity = body.extracted_gravity
    if body.extracted_temperature is not None:
        reading.extracted_temperature = body.extracted_temperature
    if body.extracted_ph is not None:
        reading.extracted_ph = body.extracted_ph
    if body.correction_notes is not None:
        reading.correction_notes = body.correction_notes
    photo.ocr_status = OcrStatusEnum.corrected
    audit = AuditLog(
        user_id=current_user.id,
        action="correct_gravity_reading",
        target_type="batch",
        target_id=batch_id,
        details={"photo_id": photo_id},
    )
    db.add(audit)
    db.commit()
    db.refresh(reading)
    return GravityReadingResponse.model_validate(reading)


@router.post("/schedule/check", response_model=ScheduleRecommendation)
def check_schedule(
    body: ScheduleCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return scheduling_service.get_schedule_recommendation(db, body, current_user)


@router.get("/schedule/gantt", response_model=GanttChartData)
def get_gantt_chart(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start_dt = None
    end_dt = None
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        except ValueError:
            pass
    return scheduling_service.get_gantt_chart_data(db, current_user, start_dt, end_dt)


@router.get("/schedule/capacity-forecast", response_model=CapacityForecast)
def get_capacity_forecast(
    forecast_days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return scheduling_service.get_capacity_forecast(db, current_user, forecast_days)


@router.get("/equipment", response_model=list)
def list_equipment(
    type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Equipment).filter(Equipment.is_active == True)
    if current_user.role != RoleEnum.super_admin:
        if current_user.brewery_id:
            query = query.filter(Equipment.brewery_id == current_user.brewery_id)
        else:
            return []
    if type:
        try:
            type_enum = EquipmentTypeEnum(type)
            query = query.filter(Equipment.type == type_enum)
        except ValueError:
            pass
    equipment_list = query.order_by(Equipment.type, Equipment.name).all()
    return [
        {
            "id": eq.id,
            "name": eq.name,
            "type": eq.type.value,
            "capacity_liters": eq.capacity_liters,
            "status": eq.status.value,
            "location": eq.location,
            "description": eq.description,
            "is_active": eq.is_active,
            "created_at": eq.created_at,
        }
        for eq in equipment_list
    ]


@router.get("/equipment/{equipment_id}/schedule", response_model=EquipmentScheduleResponse)
def get_equipment_schedule_api(
    equipment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = scheduling_service.get_equipment_schedule(db, equipment_id, current_user)
    if not result:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return result


@router.put("/{batch_id}/schedule", response_model=BatchResponse)
def update_batch_schedule(
    batch_id: int,
    body: BatchScheduleUpdate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = scheduling_service.update_batch_schedule(
        db, batch_id, body.equipment_id, body.scheduled_start, body.scheduled_end, current_user
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    recipe_name = None
    equipment_name = None
    rv = db.query(RecipeVersion).options(joinedload(RecipeVersion.recipe)).filter(RecipeVersion.id == batch.recipe_version_id).first()
    if rv and rv.recipe:
        recipe_name = rv.recipe.name
    if batch.equipment:
        equipment_name = batch.equipment.name
    return BatchResponse(
        id=batch.id,
        recipe_version_id=batch.recipe_version_id,
        equipment_id=batch.equipment_id,
        batch_number=batch.batch_number,
        target_volume_liters=batch.target_volume_liters,
        status=batch.status.value if batch.status else "planned",
        scheduled_start=batch.scheduled_start,
        scheduled_end=batch.scheduled_end,
        assigned_to=batch.assigned_to,
        notes=batch.notes,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        recipe_name=recipe_name,
        equipment_name=equipment_name,
    )

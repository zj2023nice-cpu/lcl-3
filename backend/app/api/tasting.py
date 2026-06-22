from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import TastingNote, Batch, RecipeVersion, Recipe, User, RoleEnum
from app.schemas.tasting import TastingNoteCreate, TastingNoteUpdate, TastingNoteResponse, TastingRadarData, TastingListResponse

router = APIRouter(prefix="/api/tasting", tags=["tasting"])


@router.get("/", response_model=TastingListResponse)
def list_all_tasting_notes(
    batch_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(TastingNote)
    if current_user.role != RoleEnum.super_admin:
        if not current_user.brewery_id:
            return TastingListResponse(items=[], total=0)
        query = query.join(TastingNote.batch).join(Batch.recipe_version).join(RecipeVersion.recipe).filter(
            Recipe.brewery_id == current_user.brewery_id
        )
    if batch_id:
        query = query.filter(TastingNote.batch_id == batch_id)
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(TastingNote.tasted_at >= start_dt)
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            query = query.filter(TastingNote.tasted_at <= end_dt)
        except ValueError:
            pass
    total = query.count()
    notes = query.order_by(TastingNote.tasted_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return TastingListResponse(
        items=[TastingNoteResponse.model_validate(n) for n in notes],
        total=total,
    )


@router.post("/", response_model=TastingNoteResponse)
def create_tasting_note(
    body: TastingNoteCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == body.batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    note = TastingNote(
        batch_id=body.batch_id,
        appearance=body.appearance,
        aroma=body.aroma,
        flavor=body.flavor,
        mouthfeel=body.mouthfeel,
        overall=body.overall,
        flavor_tags=body.flavor_tags,
        comment=body.comment,
        tasted_at=body.tasted_at,
        created_by=current_user.id,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return TastingNoteResponse.model_validate(note)


@router.get("/batch/{batch_id}", response_model=list[TastingNoteResponse])
def list_tasting_notes(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    notes = db.query(TastingNote).filter(TastingNote.batch_id == batch_id).order_by(
        TastingNote.created_at.desc()
    ).all()
    return [TastingNoteResponse.model_validate(n) for n in notes]


@router.put("/{note_id}", response_model=TastingNoteResponse)
def update_tasting_note(
    note_id: int,
    body: TastingNoteUpdate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    note = db.query(TastingNote).filter(TastingNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Tasting note not found")
    if note.created_by != current_user.id and current_user.role not in (RoleEnum.super_admin, RoleEnum.brewery_admin):
        raise HTTPException(status_code=403, detail="Access denied")
    if body.appearance is not None:
        note.appearance = body.appearance
    if body.aroma is not None:
        note.aroma = body.aroma
    if body.flavor is not None:
        note.flavor = body.flavor
    if body.mouthfeel is not None:
        note.mouthfeel = body.mouthfeel
    if body.overall is not None:
        note.overall = body.overall
    if body.flavor_tags is not None:
        note.flavor_tags = body.flavor_tags
    if body.comment is not None:
        note.comment = body.comment
    if body.tasted_at is not None:
        note.tasted_at = body.tasted_at
    db.commit()
    db.refresh(note)
    return TastingNoteResponse.model_validate(note)


@router.get("/batch/{batch_id}/radar", response_model=TastingRadarData)
def get_radar_data(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    notes = db.query(TastingNote).filter(TastingNote.batch_id == batch_id).all()
    labels = ["appearance", "aroma", "flavor", "mouthfeel", "overall"]
    if not notes:
        return TastingRadarData(labels=labels, values=[0.0] * len(labels))
    avg_appearance = sum(n.appearance or 0 for n in notes) / len(notes)
    avg_aroma = sum(n.aroma or 0 for n in notes) / len(notes)
    avg_flavor = sum(n.flavor or 0 for n in notes) / len(notes)
    avg_mouthfeel = sum(n.mouthfeel or 0 for n in notes) / len(notes)
    avg_overall = sum(n.overall or 0 for n in notes) / len(notes)
    values = [avg_appearance, avg_aroma, avg_flavor, avg_mouthfeel, avg_overall]
    return TastingRadarData(
        labels=labels,
        values=[round(v, 2) for v in values],
    )

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class TastingNoteCreate(BaseModel):
    batch_id: int
    appearance: Optional[float] = None
    aroma: Optional[float] = None
    flavor: Optional[float] = None
    mouthfeel: Optional[float] = None
    overall: Optional[float] = None
    flavor_tags: Optional[list[str]] = None
    comment: Optional[str] = None
    tasted_at: Optional[datetime] = None


class TastingNoteUpdate(BaseModel):
    appearance: Optional[float] = None
    aroma: Optional[float] = None
    flavor: Optional[float] = None
    mouthfeel: Optional[float] = None
    overall: Optional[float] = None
    flavor_tags: Optional[list[str]] = None
    comment: Optional[str] = None
    tasted_at: Optional[datetime] = None


class TastingNoteResponse(BaseModel):
    id: int
    batch_id: int
    appearance: Optional[float]
    aroma: Optional[float]
    flavor: Optional[float]
    mouthfeel: Optional[float]
    overall: Optional[float]
    flavor_tags: Optional[list[str]]
    comment: Optional[str]
    tasted_at: Optional[datetime]
    created_by: int
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class TastingRadarData(BaseModel):
    labels: list[str]
    values: list[float]
    expected: Optional[list[float]] = None


class TastingListResponse(BaseModel):
    items: list[TastingNoteResponse]
    total: int

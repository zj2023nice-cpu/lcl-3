from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.batch import BrewStageEnum


class BrewLogEntryCreate(BaseModel):
    stage: BrewStageEnum
    temperature: Optional[float] = None
    gravity: Optional[float] = None
    ph: Optional[float] = None
    notes: Optional[str] = None
    photo_url: Optional[str] = None


class BrewLogEntryResponse(BaseModel):
    id: int
    batch_id: int
    stage: BrewStageEnum
    timestamp: Optional[datetime]
    temperature: Optional[float]
    gravity: Optional[float]
    ph: Optional[float]
    notes: Optional[str]
    photo_url: Optional[str]

    class Config:
        from_attributes = True


class BatchCreate(BaseModel):
    recipe_version_id: int
    target_volume_liters: float
    assigned_to: Optional[int] = None
    notes: Optional[str] = None


class BatchUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[int] = None
    notes: Optional[str] = None


class BatchResponse(BaseModel):
    id: int
    recipe_version_id: int
    batch_number: str
    target_volume_liters: float
    status: str
    assigned_to: Optional[int]
    notes: Optional[str] = None
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    recipe_name: Optional[str] = None

    class Config:
        from_attributes = True


class BatchDetailResponse(BatchResponse):
    brew_logs: list[BrewLogEntryResponse] = []
    tasting_notes: list = []


class BatchListResponse(BaseModel):
    items: list[BatchResponse]
    total: int


class FermentationDataPoint(BaseModel):
    date: datetime
    gravity: float


class FermentationCurve(BaseModel):
    data_points: list[FermentationDataPoint]


class BatchCalculation(BaseModel):
    mash_efficiency: Optional[float]
    actual_abv: Optional[float]
    actual_attenuation: Optional[float]

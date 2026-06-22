from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel

from app.models.batch import BrewStageEnum, OcrStatusEnum


class BrewLogEntryCreate(BaseModel):
    stage: BrewStageEnum
    temperature: Optional[float] = None
    gravity: Optional[float] = None
    ph: Optional[float] = None
    notes: Optional[str] = None
    photo_url: Optional[str] = None
    photo_ids: Optional[List[int]] = None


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
    photos: Optional[list] = []

    class Config:
        from_attributes = True


class GravityReadingBase(BaseModel):
    raw_text: Optional[str] = None
    extracted_gravity: Optional[float] = None
    extracted_temperature: Optional[float] = None
    extracted_ph: Optional[float] = None
    confidence: Optional[float] = None


class GravityReadingCreate(GravityReadingBase):
    photo_id: int


class GravityReadingUpdate(BaseModel):
    extracted_gravity: Optional[float] = None
    extracted_temperature: Optional[float] = None
    extracted_ph: Optional[float] = None
    correction_notes: Optional[str] = None


class GravityReadingResponse(GravityReadingBase):
    id: int
    photo_id: int
    is_corrected: bool
    corrected_by: Optional[int] = None
    corrected_at: Optional[datetime] = None
    correction_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BrewPhotoBase(BaseModel):
    batch_id: int
    log_entry_id: Optional[int] = None
    original_filename: str
    stored_filename: str
    file_path: str
    thumbnail_path: Optional[str] = None
    file_size: int
    compressed_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    taken_at: Optional[datetime] = None
    has_watermark: bool = False
    ocr_status: Optional[str] = None


class BrewPhotoCreate(BaseModel):
    batch_id: int
    log_entry_id: Optional[int] = None


class BrewPhotoUpdate(BaseModel):
    log_entry_id: Optional[int] = None
    ocr_status: Optional[str] = None


class BrewPhotoResponse(BaseModel):
    id: int
    batch_id: int
    log_entry_id: Optional[int] = None
    original_filename: str
    stored_filename: str
    file_path: str
    thumbnail_path: Optional[str] = None
    file_size: int
    compressed_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    taken_at: Optional[datetime] = None
    uploader_id: Optional[int] = None
    has_watermark: bool
    ocr_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    gravity_readings: List[GravityReadingResponse] = []

    class Config:
        from_attributes = True


class PhotoUploadResponse(BaseModel):
    photos: List[BrewPhotoResponse]
    failed: List[dict] = []


class OcrResultResponse(BaseModel):
    photo_id: int
    status: str
    gravity_reading: Optional[GravityReadingResponse] = None
    error: Optional[str] = None
    install_hint: Optional[str] = None


class OcrStatusResponse(BaseModel):
    available: bool
    pytesseract_installed: bool
    tesseract_binary_found: bool
    error_message: Optional[str] = None
    install_hint: Optional[str] = None


class BatchCreate(BaseModel):
    recipe_version_id: int
    target_volume_liters: float
    equipment_id: Optional[int] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    assigned_to: Optional[int] = None
    notes: Optional[str] = None


class BatchUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[int] = None
    notes: Optional[str] = None


class BatchResponse(BaseModel):
    id: int
    recipe_version_id: int
    equipment_id: Optional[int] = None
    batch_number: str
    target_volume_liters: float
    status: str
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    assigned_to: Optional[int]
    notes: Optional[str] = None
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    recipe_name: Optional[str] = None
    equipment_name: Optional[str] = None

    class Config:
        from_attributes = True


class BatchDetailResponse(BatchResponse):
    brew_logs: list[BrewLogEntryResponse] = []
    tasting_notes: list = []
    photos: list = []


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

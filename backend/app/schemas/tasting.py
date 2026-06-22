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


class TastingTrendPoint(BaseModel):
    date: str
    tasting_id: int
    batch_id: int
    batch_number: str
    appearance: Optional[float]
    aroma: Optional[float]
    flavor: Optional[float]
    mouthfeel: Optional[float]
    overall: Optional[float]


class TastingTrendResponse(BaseModel):
    trend: list[TastingTrendPoint]
    stats: dict


class TastingAnomaly(BaseModel):
    tasting_id: int
    batch_id: int
    batch_number: str
    date: str
    category: str
    score: float
    mean: float
    std: float
    z_score: float
    severity: str
    comment: Optional[str]


class TastingAnomalyResponse(BaseModel):
    anomalies: list[TastingAnomaly]
    summary: dict


class MaterialUsage(BaseModel):
    total_malt_kg: float
    total_hop_g: float
    yeast_strains: list[str]
    malt_items: list[dict]
    hop_items: list[dict]


class ProcessParams(BaseModel):
    mash_temp_avg: Optional[float]
    mash_ph_avg: Optional[float]
    boil_temp_avg: Optional[float]
    ferment_temp_avg: Optional[float]
    ferment_gravity_start: Optional[float]
    ferment_gravity_end: Optional[float]
    abv_actual: Optional[float]
    log_entries_count: int


class CorrelationResult(BaseModel):
    factor_name: str
    factor_category: str
    correlation: float
    p_value: Optional[float]
    direction: str
    strength: str
    sample_count: int


class TastingCorrelationResponse(BaseModel):
    target_category: str
    correlations: list[CorrelationResult]
    sample_size: int
    insights: list[str]

from datetime import datetime
from typing import Optional, List
from enum import Enum

from pydantic import BaseModel, Field


class ConflictTypeEnum(str, Enum):
    time_overlap = "time_overlap"
    capacity_exceeded = "capacity_exceeded"
    equipment_unavailable = "equipment_unavailable"


class ScheduleCheckRequest(BaseModel):
    recipe_version_id: int
    equipment_id: Optional[int] = None
    target_volume_liters: float
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    exclude_batch_id: Optional[int] = None


class TimeSlot(BaseModel):
    start: datetime
    end: datetime


class ConflictBatchInfo(BaseModel):
    batch_id: int
    batch_number: str
    recipe_name: Optional[str] = None
    scheduled_start: datetime
    scheduled_end: datetime
    target_volume_liters: float
    conflict_type: ConflictTypeEnum


class ConflictInfo(BaseModel):
    has_conflict: bool
    conflicts: List[ConflictBatchInfo] = Field(default_factory=list)
    conflicting_equipment_ids: List[int] = Field(default_factory=list)


class AlternativeSchedule(BaseModel):
    equipment_id: int
    equipment_name: str
    equipment_type: str
    scheduled_start: datetime
    scheduled_end: datetime
    capacity_liters: float
    utilization_percent: float
    wait_hours: float
    score: float


class ScheduleRecommendation(BaseModel):
    has_conflict: bool
    conflicts: List[ConflictBatchInfo] = Field(default_factory=list)
    alternatives: List[AlternativeSchedule] = Field(default_factory=list)
    optimal_schedule: Optional[AlternativeSchedule] = None


class GanttTask(BaseModel):
    id: str
    task: str
    batch_id: Optional[int] = None
    batch_number: Optional[str] = None
    recipe_name: Optional[str] = None
    start: datetime
    end: datetime
    progress: float = 0.0
    status: str
    target_volume_liters: Optional[float] = None
    equipment_id: Optional[int] = None
    equipment_name: Optional[str] = None


class GanttResource(BaseModel):
    id: int
    name: str
    type: str
    capacity_liters: float
    status: str
    tasks: List[GanttTask] = Field(default_factory=list)


class GanttChartData(BaseModel):
    resources: List[GanttResource] = Field(default_factory=list)
    time_start: datetime
    time_end: datetime


class CapacityBottleneck(BaseModel):
    date: datetime
    equipment_id: int
    equipment_name: str
    equipment_type: str
    utilization_percent: float
    scheduled_batches: int
    total_capacity_liters: float
    used_capacity_liters: float
    is_bottleneck: bool


class CapacityForecast(BaseModel):
    forecast_days: int
    bottlenecks: List[CapacityBottleneck] = Field(default_factory=list)
    overall_utilization: float
    peak_utilization_date: Optional[datetime] = None
    peak_utilization: float
    recommendations: List[str] = Field(default_factory=list)


class EquipmentScheduleResponse(BaseModel):
    equipment_id: int
    equipment_name: str
    equipment_type: str
    capacity_liters: float
    status: str
    is_available: bool
    next_available_time: Optional[datetime] = None
    current_batch: Optional[dict] = None
    upcoming_batches: List[dict] = Field(default_factory=list)


class BatchScheduleUpdate(BaseModel):
    equipment_id: Optional[int] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None

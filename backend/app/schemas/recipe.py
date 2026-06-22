from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel

from app.models.recipe import AdditionTypeEnum


class MaltBillItemCreate(BaseModel):
    inventory_item_id: Optional[int] = None
    name: Optional[str] = None
    weight_kg: float
    potential_yield: Optional[float] = None


class MaltBillItemResponse(BaseModel):
    id: int
    inventory_item_id: Optional[int] = None
    name: Optional[str] = None
    weight_kg: float
    potential_yield: Optional[float]

    class Config:
        from_attributes = True


class HopScheduleItemCreate(BaseModel):
    inventory_item_id: Optional[int] = None
    name: Optional[str] = None
    weight_g: float
    aa_percent: Optional[float] = None
    add_time_minutes: Optional[float] = None
    addition_type: AdditionTypeEnum


class HopScheduleItemResponse(BaseModel):
    id: int
    inventory_item_id: Optional[int] = None
    name: Optional[str] = None
    weight_g: float
    aa_percent: Optional[float]
    add_time_minutes: Optional[float]
    addition_type: AdditionTypeEnum

    class Config:
        from_attributes = True


class YeastSelectionCreate(BaseModel):
    strain_name: str
    pitch_rate: Optional[float] = None
    cell_count: Optional[float] = None


class YeastSelectionResponse(BaseModel):
    id: int
    strain_name: str
    pitch_rate: Optional[float]
    cell_count: Optional[float]

    class Config:
        from_attributes = True


class WaterProfileCreate(BaseModel):
    source_ca: Optional[float] = None
    source_mg: Optional[float] = None
    source_na: Optional[float] = None
    source_so4: Optional[float] = None
    source_cl: Optional[float] = None
    source_hco3: Optional[float] = None
    target_style: Optional[str] = None
    adjustments: Optional[dict] = None


class WaterProfileResponse(BaseModel):
    id: int
    source_ca: Optional[float]
    source_mg: Optional[float]
    source_na: Optional[float]
    source_so4: Optional[float]
    source_cl: Optional[float]
    source_hco3: Optional[float]
    target_style: Optional[str]
    adjustments: Optional[dict]

    class Config:
        from_attributes = True


class RecipeVersionCreate(BaseModel):
    target_volume_liters: float
    notes: Optional[str] = None
    malt_bill: list[MaltBillItemCreate]
    hop_schedule: list[HopScheduleItemCreate]
    yeast: YeastSelectionCreate
    water: WaterProfileCreate


class RecipeVersionResponse(BaseModel):
    id: int
    recipe_id: int
    version_number: int
    target_volume_liters: float
    notes: Optional[str]
    created_at: Optional[datetime]
    malt_bill: list[MaltBillItemResponse] = []
    hop_schedule: list[HopScheduleItemResponse] = []
    yeast_selections: list[YeastSelectionResponse] = []
    water_profiles: list[WaterProfileResponse] = []

    class Config:
        from_attributes = True


class RecipeCreate(BaseModel):
    name: str
    name_pinyin: Optional[str] = None
    tags: Optional[List[str]] = None


class RecipeUpdate(BaseModel):
    name: Optional[str] = None
    name_pinyin: Optional[str] = None
    tags: Optional[List[str]] = None


class RecipeResponse(BaseModel):
    id: int
    name: str
    name_pinyin: Optional[str]
    tags: Optional[List[str]]
    brewery_id: int
    created_by: int
    current_version_id: Optional[int]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    versions: Optional[list[RecipeVersionResponse]] = None

    class Config:
        from_attributes = True


class RecipeListResponse(BaseModel):
    items: list[RecipeResponse]
    total: int


class RecipeCalculationResult(BaseModel):
    estimated_og: float
    estimated_fg: float
    estimated_abv: float
    estimated_ibu: float
    estimated_srm: float


class RecipeAdvancedSearch(BaseModel):
    name: Optional[str] = None
    name_pinyin: Optional[str] = None
    style: Optional[str] = None
    tags: Optional[List[str]] = None
    tag_match: Optional[str] = "any"
    malt_names: Optional[List[str]] = None
    hop_names: Optional[List[str]] = None
    yeast_names: Optional[List[str]] = None
    ingredient_match: Optional[str] = "any"
    created_by: Optional[int] = None
    sort_by: Optional[str] = "updated_at"
    sort_order: Optional[str] = "desc"
    page: Optional[int] = 1
    page_size: Optional[int] = 50


class RecipeAdvancedResponse(BaseModel):
    id: int
    name: str
    name_pinyin: Optional[str]
    tags: Optional[List[str]]
    brewery_id: int
    created_by: int
    current_version_id: Optional[int]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    style: Optional[str]
    avg_rating: Optional[float]
    use_count: Optional[int]
    version_count: Optional[int]


class RecipeAdvancedListResponse(BaseModel):
    items: List[RecipeAdvancedResponse]
    total: int


class RecipeViewCreate(BaseModel):
    name: str
    filters: dict
    sort_by: Optional[str] = None
    sort_order: Optional[str] = "desc"
    is_default: Optional[int] = 0


class RecipeViewUpdate(BaseModel):
    name: Optional[str] = None
    filters: Optional[dict] = None
    sort_by: Optional[str] = None
    sort_order: Optional[str] = None
    is_default: Optional[int] = None


class RecipeViewResponse(BaseModel):
    id: int
    user_id: int
    name: str
    filters: dict
    sort_by: Optional[str]
    sort_order: Optional[str]
    is_default: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

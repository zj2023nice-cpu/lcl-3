import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Body
from fastapi.responses import Response
from sqlalchemy import func, and_, or_, desc, asc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import (
    Recipe, RecipeVersion, MaltBillItem, HopScheduleItem,
    YeastSelection, WaterProfile, InventoryItem, AuditLog,
    User, RoleEnum, RecipeView, Batch, TastingNote,
)
from app.schemas.recipe import (
    RecipeCreate, RecipeUpdate, RecipeResponse,
    RecipeVersionCreate, RecipeVersionResponse,
    MaltBillItemCreate, MaltBillItemResponse,
    HopScheduleItemCreate, HopScheduleItemResponse,
    YeastSelectionCreate, YeastSelectionResponse,
    WaterProfileCreate, WaterProfileResponse,
    RecipeCalculationResult, RecipeListResponse,
    RecipeAdvancedSearch, RecipeAdvancedListResponse, RecipeAdvancedResponse,
    RecipeViewCreate, RecipeViewUpdate, RecipeViewResponse,
)
from app.services.recipe_calculator import calculate_recipe
from app.utils.beerxml import export_recipe_to_beerxml

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


def _build_version_response(version: RecipeVersion) -> RecipeVersionResponse:
    return RecipeVersionResponse(
        id=version.id,
        recipe_id=version.recipe_id,
        version_number=version.version_number,
        target_volume_liters=version.target_volume_liters,
        notes=version.notes,
        created_at=version.created_at,
        malt_bill=[
            MaltBillItemResponse(
                id=m.id,
                inventory_item_id=m.inventory_item_id,
                name=m.name or (m.inventory_item.name if m.inventory_item else None),
                weight_kg=m.weight_kg,
                potential_yield=m.potential_yield,
            )
            for m in version.malt_bill
        ],
        hop_schedule=[
            HopScheduleItemResponse(
                id=h.id,
                inventory_item_id=h.inventory_item_id,
                name=h.name or (h.inventory_item.name if h.inventory_item else None),
                weight_g=h.weight_g,
                aa_percent=h.aa_percent,
                add_time_minutes=h.add_time_minutes,
                addition_type=h.addition_type,
            )
            for h in version.hop_schedule
        ],
        yeast_selections=[YeastSelectionResponse.model_validate(y) for y in version.yeast_selections],
        water_profiles=[WaterProfileResponse.model_validate(w) for w in version.water_profiles],
    )


def _build_recipe_response(recipe: Recipe, include_versions: bool = False) -> RecipeResponse:
    versions = None
    if include_versions:
        versions = [_build_version_response(v) for v in recipe.versions]
    return RecipeResponse(
        id=recipe.id,
        name=recipe.name,
        name_pinyin=recipe.name_pinyin,
        tags=recipe.tags,
        brewery_id=recipe.brewery_id,
        created_by=recipe.created_by,
        current_version_id=recipe.current_version_id,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
        versions=versions,
    )


@router.post("/", response_model=RecipeResponse)
def create_recipe(
    request: Request,
    body: RecipeCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if not current_user.brewery_id:
        raise HTTPException(status_code=400, detail="User is not assigned to a brewery")
    recipe = Recipe(
        name=body.name,
        name_pinyin=body.name_pinyin,
        tags=body.tags,
        brewery_id=current_user.brewery_id,
        created_by=current_user.id,
    )
    db.add(recipe)
    db.flush()
    audit = AuditLog(
        user_id=current_user.id,
        action="create_recipe",
        target_type="recipe",
        target_id=recipe.id,
        details={"name": recipe.name, "brewery_id": recipe.brewery_id},
        ip_address=request.client.host,
    )
    db.add(audit)
    db.commit()
    db.refresh(recipe)
    return _build_recipe_response(recipe)


@router.get("/", response_model=RecipeListResponse)
def list_recipes(
    brewery_id: Optional[int] = None,
    include_versions: bool = Query(False),
    name: Optional[str] = None,
    style: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Recipe)
    if include_versions:
        query = query.options(
            joinedload(Recipe.versions).joinedload(RecipeVersion.malt_bill),
            joinedload(Recipe.versions).joinedload(RecipeVersion.hop_schedule),
            joinedload(Recipe.versions).joinedload(RecipeVersion.yeast_selections),
            joinedload(Recipe.versions).joinedload(RecipeVersion.water_profiles),
        )
    target_brewery = brewery_id
    if current_user.role != RoleEnum.super_admin:
        if not current_user.brewery_id:
            return RecipeListResponse(items=[], total=0)
        target_brewery = current_user.brewery_id
    if target_brewery:
        query = query.filter(Recipe.brewery_id == target_brewery)
    if name:
        query = query.filter(Recipe.name.like(f"%{name}%"))
    if style:
        query = query.join(Recipe.versions).join(RecipeVersion.water_profiles).filter(
            WaterProfile.target_style == style
        )
    total = query.count()
    recipes = query.order_by(Recipe.updated_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [_build_recipe_response(r, include_versions=include_versions) for r in recipes]
    return RecipeListResponse(items=items, total=total)


@router.get("/{recipe_id}", response_model=RecipeResponse)
def get_recipe(
    recipe_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).options(
        joinedload(Recipe.versions).joinedload(RecipeVersion.malt_bill)
    ).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return _build_recipe_response(recipe, include_versions=True)


@router.put("/{recipe_id}", response_model=RecipeResponse)
def update_recipe(
    recipe_id: int,
    body: RecipeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role not in (RoleEnum.super_admin, RoleEnum.brewery_admin, RoleEnum.brewer):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    if body.name is not None:
        recipe.name = body.name
    if body.name_pinyin is not None:
        recipe.name_pinyin = body.name_pinyin
    if body.tags is not None:
        recipe.tags = body.tags
    db.commit()
    db.refresh(recipe)
    return _build_recipe_response(recipe)


@router.post("/{recipe_id}/versions", response_model=RecipeVersionResponse)
def create_version(
    request: Request,
    recipe_id: int,
    body: RecipeVersionCreate,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    max_version = db.query(RecipeVersion).filter(
        RecipeVersion.recipe_id == recipe_id
    ).order_by(RecipeVersion.version_number.desc()).first()
    next_number = (max_version.version_number + 1) if max_version else 1
    version = RecipeVersion(
        recipe_id=recipe_id,
        version_number=next_number,
        target_volume_liters=body.target_volume_liters,
        notes=body.notes,
    )
    db.add(version)
    db.flush()
    for malt in body.malt_bill:
        potential_yield = malt.potential_yield
        if potential_yield is None and malt.inventory_item_id:
            inv = db.query(InventoryItem).filter(InventoryItem.id == malt.inventory_item_id).first()
            if inv and inv.potential_yield:
                potential_yield = inv.potential_yield
        db.add(MaltBillItem(
            version_id=version.id,
            inventory_item_id=malt.inventory_item_id,
            name=malt.name,
            weight_kg=malt.weight_kg,
            potential_yield=potential_yield,
        ))
    for hop in body.hop_schedule:
        aa = hop.aa_percent
        if aa is None and hop.inventory_item_id:
            inv = db.query(InventoryItem).filter(InventoryItem.id == hop.inventory_item_id).first()
            if inv and inv.default_aa:
                aa = inv.default_aa
        db.add(HopScheduleItem(
            version_id=version.id,
            inventory_item_id=hop.inventory_item_id,
            name=hop.name,
            weight_g=hop.weight_g,
            aa_percent=aa,
            add_time_minutes=hop.add_time_minutes,
            addition_type=hop.addition_type,
        ))
    db.add(YeastSelection(
        version_id=version.id,
        strain_name=body.yeast.strain_name,
        pitch_rate=body.yeast.pitch_rate,
        cell_count=body.yeast.cell_count,
    ))
    db.add(WaterProfile(
        version_id=version.id,
        source_ca=body.water.source_ca,
        source_mg=body.water.source_mg,
        source_na=body.water.source_na,
        source_so4=body.water.source_so4,
        source_cl=body.water.source_cl,
        source_hco3=body.water.source_hco3,
        target_style=body.water.target_style,
        adjustments=body.water.adjustments,
    ))
    recipe.current_version_id = version.id
    recipe.updated_at = datetime.utcnow()
    audit = AuditLog(
        user_id=current_user.id,
        action="create_recipe_version",
        target_type="recipe_version",
        target_id=version.id,
        details={"recipe_id": recipe_id, "version_number": next_number},
        ip_address=request.client.host,
    )
    db.add(audit)
    db.commit()
    db.refresh(version)
    return _build_version_response(version)


@router.get("/{recipe_id}/versions", response_model=list[RecipeVersionResponse])
def list_versions(
    recipe_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    versions = db.query(RecipeVersion).filter(
        RecipeVersion.recipe_id == recipe_id
    ).order_by(RecipeVersion.version_number).all()
    return [_build_version_response(v) for v in versions]


@router.get("/{recipe_id}/versions/{version_id}", response_model=RecipeVersionResponse)
def get_version(
    recipe_id: int,
    version_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    version = db.query(RecipeVersion).filter(
        RecipeVersion.id == version_id,
        RecipeVersion.recipe_id == recipe_id,
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return _build_version_response(version)


@router.get("/{recipe_id}/calculate", response_model=RecipeCalculationResult)
def calculate_recipe_endpoint(
    recipe_id: int,
    version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    target_version_id = version_id or recipe.current_version_id
    if not target_version_id:
        raise HTTPException(status_code=400, detail="No version available for calculation")
    version = db.query(RecipeVersion).filter(
        RecipeVersion.id == target_version_id,
        RecipeVersion.recipe_id == recipe_id,
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    malt_items = [
        MaltBillItemCreate(
            inventory_item_id=m.inventory_item_id,
            weight_kg=m.weight_kg,
            potential_yield=m.potential_yield,
        )
        for m in version.malt_bill
    ]
    hop_items = [
        HopScheduleItemCreate(
            inventory_item_id=h.inventory_item_id,
            weight_g=h.weight_g,
            aa_percent=h.aa_percent,
            add_time_minutes=h.add_time_minutes,
            addition_type=h.addition_type,
        )
        for h in version.hop_schedule
    ]
    yeast_data = None
    if version.yeast_selections:
        y = version.yeast_selections[0]
        yeast_data = YeastSelectionCreate(
            strain_name=y.strain_name,
            pitch_rate=y.pitch_rate,
            cell_count=y.cell_count,
        )
    else:
        yeast_data = YeastSelectionCreate(strain_name="Unknown")
    water_data = None
    if version.water_profiles:
        w = version.water_profiles[0]
        water_data = WaterProfileCreate(
            source_ca=w.source_ca,
            source_mg=w.source_mg,
            source_na=w.source_na,
            source_so4=w.source_so4,
            source_cl=w.source_cl,
            source_hco3=w.source_hco3,
            target_style=w.target_style,
            adjustments=w.adjustments,
        )
    else:
        water_data = WaterProfileCreate()
    version_data = RecipeVersionCreate(
        target_volume_liters=version.target_volume_liters,
        notes=version.notes,
        malt_bill=malt_items,
        hop_schedule=hop_items,
        yeast=yeast_data,
        water=water_data,
    )
    return calculate_recipe(version_data)


def _compare_malt_bill(v1, v2):
    """对比麦芽用量对比，逐项对比

    返回格式:
    [
        {
            "name": "...",
            "value_a": 重量kg (kg
            "value_b": ...,
            "change_type": "added" | "removed" | "changed" | "unchanged",
            "diff": 差值 (b - a)
        },
        ...
    ]
    """
    result = []
    v1_map = {m.name or f"malt_{m.id}": m for m in v1.malt_bill}
    v2_map = {m.name or f"malt_{m.id}": m for m in v2.malt_bill}
    
    all_keys = set(v1_map.keys()) | set(v2_map.keys())
    
    for key in sorted(all_keys):
        m1 = v1_map.get(key)
        m2 = v2_map.get(key)
        
        name = m1.name if m1 else m2.name
        val_a = m1.weight_kg if m1 else 0
        val_b = m2.weight_kg if m2 else 0
        
        if m1 and m2:
            if abs(val_a - val_b) < 0.001:
                change_type = "unchanged"
            else:
                change_type = "changed"
        elif m2 and not m1:
            change_type = "added"
        else:
            change_type = "removed"
        
        result.append({
            "name": name,
            "value_a": val_a,
            "value_b": val_b,
            "change_type": change_type,
            "diff": val_b - val_a,
            "potential_yield_a": m1.potential_yield if m1 else None,
            "potential_yield_b": m2.potential_yield if m2 else None,
        })
    
    return result


def _compare_hop_schedule(v1, v2):
    """对比酒花计划，逐项对比用量和时间

    返回格式:
    [
        {
            "name": "...",
            "weight_a": g,
            "weight_b": g,
            "time_a": min,
            "time_b": min,
            "weight_change": "added" | "removed" | "changed" | "unchanged",
            "time_change": "added" | "removed" | "changed" | "unchanged",
            "weight_diff": 差值,
            "time_diff": 差值,
            "aa_percent_a": ...,
            "aa_percent_b": ...,
            "addition_type_a": ...,
            "addition_type_b": ...,
        },
        ...
    ]
    """
    result = []
    v1_map = {h.name or f"hop_{h.id}": h for h in v1.hop_schedule}
    v2_map = {h.name or f"hop_{h.id}": h for h in v2.hop_schedule}
    
    all_keys = set(v1_map.keys()) | set(v2_map.keys())
    
    for key in sorted(all_keys):
        h1 = v1_map.get(key)
        h2 = v2_map.get(key)
        
        name = h1.name if h1 else h2.name
        weight_a = h1.weight_g if h1 else 0
        weight_b = h2.weight_g if h2 else 0
        time_a = h1.add_time_minutes if h1 else 0
        time_b = h2.add_time_minutes if h2 else 0
        
        if h1 and h2:
            weight_change = "unchanged" if abs(weight_a - weight_b) < 0.001 else "changed"
            time_change = "unchanged" if abs(time_a - time_b) < 0.001 else "changed"
        elif h2 and not h1:
            weight_change = "added"
            time_change = "added"
        else:
            weight_change = "removed"
            time_change = "removed"
        
        result.append({
            "name": name,
            "weight_a": weight_a,
            "weight_b": weight_b,
            "time_a": time_a,
            "time_b": time_b,
            "weight_change": weight_change,
            "time_change": time_change,
            "weight_diff": weight_b - weight_a,
            "time_diff": time_b - time_a,
            "aa_percent_a": h1.aa_percent if h1 else None,
            "aa_percent_b": h2.aa_percent if h2 else None,
            "addition_type_a": h1.addition_type if h1 else None,
            "addition_type_b": h2.addition_type if h2 else None,
        })
    
    return result


def _compare_water_profile(v1, v2):
    """对比水化学参数

    返回格式:
    {
        "ca": {"value_a": , "value_b": , "change_type": , "diff": },
        ...
    }
    """
    IONS = ["source_ca", "source_mg", "source_na", "source_so4", "source_cl", "source_hco3"]
    
    w1 = v1.water_profiles[0] if v1.water_profiles else None
    w2 = v2.water_profiles[0] if v2.water_profiles else None
    
    result = {}
    for ion in IONS:
        val_a = getattr(w1, ion, 0) or 0
        val_b = getattr(w2, ion, 0) or 0
        
        if abs(val_a - val_b) < 0.001:
            change_type = "unchanged"
        else:
            change_type = "changed"
        
        result[ion] = {
            "value_a": val_a,
            "value_b": val_b,
            "change_type": change_type,
            "diff": val_b - val_a,
        }
    
    style_a = w1.target_style if w1 else None
    style_b = w2.target_style if w2 else None
    result["target_style"] = {
        "value_a": style_a,
        "value_b": style_b,
        "change_type": "unchanged" if style_a == style_b else "changed",
    }
    
    return result


@router.get("/{recipe_id}/compare")
def compare_versions(
    recipe_id: int,
    version1: int = Query(...),
    version2: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    v1 = db.query(RecipeVersion).filter(
        RecipeVersion.id == version1,
        RecipeVersion.recipe_id == recipe_id,
    ).first()
    v2 = db.query(RecipeVersion).filter(
        RecipeVersion.id == version2,
        RecipeVersion.recipe_id == recipe_id,
    ).first()
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="Version not found")
    
    v1_resp = _build_version_response(v1)
    v2_resp = _build_version_response(v2)
    
    diff = {
        "version_a": v1_resp.model_dump(),
        "version_b": v2_resp.model_dump(),
        "version_a_number": v1.version_number,
        "version_b_number": v2.version_number,
        "malt_bill_compare": _compare_malt_bill(v1, v2),
        "hop_schedule_compare": _compare_hop_schedule(v1, v2),
        "water_profile_compare": _compare_water_profile(v1, v2),
        "target_volume": {
            "value_a": v1.target_volume_liters,
            "value_b": v2.target_volume_liters,
            "change_type": "unchanged" if abs(v1.target_volume_liters - v2.target_volume_liters) < 0.001 else "changed",
            "diff": v2.target_volume_liters - v1.target_volume_liters,
        },
    }
    
    return diff


@router.delete("/{recipe_id}")
def delete_recipe(
    request: Request,
    recipe_id: int,
    current_user: User = Depends(require_role(RoleEnum.brewer, RoleEnum.brewery_admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    audit = AuditLog(
        user_id=current_user.id,
        action="soft_delete_recipe",
        target_type="recipe",
        target_id=recipe.id,
        details={"name": recipe.name, "brewery_id": recipe.brewery_id},
        ip_address=request.client.host,
    )
    db.add(audit)
    db.delete(recipe)
    db.commit()
    return {"message": "Recipe deleted"}


@router.get("/{recipe_id}/versions/{version_id}/export")
def export_recipe_beerxml(
    recipe_id: int,
    version_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).options(
        joinedload(Recipe.versions)
        .joinedload(RecipeVersion.malt_bill).joinedload(MaltBillItem.inventory_item),
        joinedload(Recipe.versions)
        .joinedload(RecipeVersion.hop_schedule).joinedload(HopScheduleItem.inventory_item),
        joinedload(Recipe.versions).joinedload(RecipeVersion.yeast_selections),
        joinedload(Recipe.versions).joinedload(RecipeVersion.water_profiles),
    ).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != recipe.brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    version = next((v for v in recipe.versions if v.id == version_id), None)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    xml = export_recipe_to_beerxml(recipe.name, version)
    filename = f"{recipe.name.replace(' ', '_')}_v{version.version_number}.xml"
    return Response(
        content=xml,
        media_type="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/search", response_model=RecipeAdvancedListResponse)
def advanced_search_recipes(
    body: RecipeAdvancedSearch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    use_count_subq = (
        db.query(
            RecipeVersion.recipe_id.label("recipe_id"),
            func.count(Batch.id).label("use_count")
        )
        .outerjoin(Batch, Batch.recipe_version_id == RecipeVersion.id)
        .group_by(RecipeVersion.recipe_id)
        .subquery()
    )

    rating_subq = (
        db.query(
            RecipeVersion.recipe_id.label("recipe_id"),
            func.avg(TastingNote.overall).label("avg_rating")
        )
        .outerjoin(Batch, Batch.recipe_version_id == RecipeVersion.id)
        .outerjoin(TastingNote, TastingNote.batch_id == Batch.id)
        .group_by(RecipeVersion.recipe_id)
        .subquery()
    )

    version_count_subq = (
        db.query(
            RecipeVersion.recipe_id.label("recipe_id"),
            func.count(RecipeVersion.id).label("version_count")
        )
        .group_by(RecipeVersion.recipe_id)
        .subquery()
    )

    style_subq = (
        db.query(
            RecipeVersion.recipe_id.label("recipe_id"),
            WaterProfile.target_style.label("style")
        )
        .outerjoin(WaterProfile, WaterProfile.version_id == RecipeVersion.id)
        .distinct()
        .subquery()
    )

    query = (
        db.query(
            Recipe,
            style_subq.c.style,
            use_count_subq.c.use_count,
            rating_subq.c.avg_rating,
            version_count_subq.c.version_count
        )
        .outerjoin(style_subq, style_subq.c.recipe_id == Recipe.id)
        .outerjoin(use_count_subq, use_count_subq.c.recipe_id == Recipe.id)
        .outerjoin(rating_subq, rating_subq.c.recipe_id == Recipe.id)
        .outerjoin(version_count_subq, version_count_subq.c.recipe_id == Recipe.id)
    )

    if current_user.role != RoleEnum.super_admin:
        if not current_user.brewery_id:
            return RecipeAdvancedListResponse(items=[], total=0)
        query = query.filter(Recipe.brewery_id == current_user.brewery_id)

    if body.name:
        query = query.filter(Recipe.name.like(f"%{body.name}%"))

    if body.name_pinyin:
        query = query.filter(Recipe.name_pinyin.like(f"%{body.name_pinyin.upper()}%"))

    if body.style:
        query = query.filter(style_subq.c.style == body.style)

    if body.tags:
        if body.tag_match == "all":
            tag_filters = [Recipe.tags.like(f'%"{tag}"%') for tag in body.tags]
            query = query.filter(and_(*tag_filters))
        else:
            tag_filters = [Recipe.tags.like(f'%"{tag}"%') for tag in body.tags]
            query = query.filter(or_(*tag_filters))

    if body.created_by:
        query = query.filter(Recipe.created_by == body.created_by)

    if body.malt_names or body.hop_names or body.yeast_names:
        version_query = db.query(RecipeVersion.recipe_id).distinct()
        if body.malt_names:
            malt_subq = version_query.join(MaltBillItem, MaltBillItem.version_id == RecipeVersion.id)
            if body.ingredient_match == "all":
                for name in body.malt_names:
                    malt_subq = malt_subq.filter(MaltBillItem.name.like(f"%{name}%"))
            else:
                malt_filters = [MaltBillItem.name.like(f"%{name}%") for name in body.malt_names]
                malt_subq = malt_subq.filter(or_(*malt_filters))
            version_query = malt_subq
        if body.hop_names:
            hop_subq = version_query.join(HopScheduleItem, HopScheduleItem.version_id == RecipeVersion.id)
            if body.ingredient_match == "all":
                for name in body.hop_names:
                    hop_subq = hop_subq.filter(HopScheduleItem.name.like(f"%{name}%"))
            else:
                hop_filters = [HopScheduleItem.name.like(f"%{name}%") for name in body.hop_names]
                hop_subq = hop_subq.filter(or_(*hop_filters))
            version_query = hop_subq
        if body.yeast_names:
            yeast_subq = version_query.join(YeastSelection, YeastSelection.version_id == RecipeVersion.id)
            if body.ingredient_match == "all":
                for name in body.yeast_names:
                    yeast_subq = yeast_subq.filter(YeastSelection.strain_name.like(f"%{name}%"))
            else:
                yeast_filters = [YeastSelection.strain_name.like(f"%{name}%") for name in body.yeast_names]
                yeast_subq = yeast_subq.filter(or_(*yeast_filters))
            version_query = yeast_subq
        recipe_ids = [rv.recipe_id for rv in version_query.all()]
        query = query.filter(Recipe.id.in_(recipe_ids))

    total = query.count()

    sort_column = Recipe.updated_at
    if body.sort_by == "rating":
        sort_column = rating_subq.c.avg_rating
    elif body.sort_by == "use_count":
        sort_column = use_count_subq.c.use_count
    elif body.sort_by == "created_at":
        sort_column = Recipe.created_at
    elif body.sort_by == "name":
        sort_column = Recipe.name

    if body.sort_order == "asc":
        query = query.order_by(asc(sort_column))
    else:
        query = query.order_by(desc(sort_column))

    page = max(1, body.page or 1)
    page_size = min(max(1, body.page_size or 50), 200)
    results = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for recipe, style, use_count, avg_rating, version_count in results:
        items.append(RecipeAdvancedResponse(
            id=recipe.id,
            name=recipe.name,
            name_pinyin=recipe.name_pinyin,
            tags=recipe.tags or [],
            brewery_id=recipe.brewery_id,
            created_by=recipe.created_by,
            current_version_id=recipe.current_version_id,
            created_at=recipe.created_at,
            updated_at=recipe.updated_at,
            style=style,
            avg_rating=round(float(avg_rating), 2) if avg_rating else None,
            use_count=use_count or 0,
            version_count=version_count or 0,
        ))

    return RecipeAdvancedListResponse(items=items, total=total)


@router.get("/meta/styles")
def get_style_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_brewery = None
    if current_user.role != RoleEnum.super_admin:
        target_brewery = current_user.brewery_id

    query = (
        db.query(WaterProfile.target_style)
        .join(RecipeVersion, RecipeVersion.id == WaterProfile.version_id)
        .join(Recipe, Recipe.id == RecipeVersion.recipe_id)
        .filter(WaterProfile.target_style.isnot(None))
        .filter(WaterProfile.target_style != "")
    )
    if target_brewery:
        query = query.filter(Recipe.brewery_id == target_brewery)
    styles = query.distinct().all()
    return [s[0] for s in styles if s[0]]


@router.get("/meta/tags")
def get_tag_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_brewery = None
    if current_user.role != RoleEnum.super_admin:
        target_brewery = current_user.brewery_id

    query = db.query(Recipe.tags).filter(Recipe.tags.isnot(None))
    if target_brewery:
        query = query.filter(Recipe.brewery_id == target_brewery)

    tag_set = set()
    for (tags,) in query.all():
        if isinstance(tags, list):
            for t in tags:
                if t:
                    tag_set.add(t)
    return sorted(list(tag_set))


@router.get("/views", response_model=list[RecipeViewResponse])
def list_recipe_views(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    views = (
        db.query(RecipeView)
        .filter(RecipeView.user_id == current_user.id)
        .order_by(RecipeView.is_default.desc(), RecipeView.updated_at.desc())
        .all()
    )
    return views


@router.post("/views", response_model=RecipeViewResponse)
def create_recipe_view(
    body: RecipeViewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.is_default:
        db.query(RecipeView).filter(RecipeView.user_id == current_user.id).update(
            {RecipeView.is_default: 0}
        )
    view = RecipeView(
        user_id=current_user.id,
        name=body.name,
        filters=body.filters,
        sort_by=body.sort_by,
        sort_order=body.sort_order,
        is_default=body.is_default or 0,
    )
    db.add(view)
    db.commit()
    db.refresh(view)
    return view


@router.put("/views/{view_id}", response_model=RecipeViewResponse)
def update_recipe_view(
    view_id: int,
    body: RecipeViewUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    view = db.query(RecipeView).filter(
        RecipeView.id == view_id,
        RecipeView.user_id == current_user.id,
    ).first()
    if not view:
        raise HTTPException(status_code=404, detail="View not found")
    if body.is_default:
        db.query(RecipeView).filter(
            RecipeView.user_id == current_user.id,
            RecipeView.id != view_id,
        ).update({RecipeView.is_default: 0})
    if body.name is not None:
        view.name = body.name
    if body.filters is not None:
        view.filters = body.filters
    if body.sort_by is not None:
        view.sort_by = body.sort_by
    if body.sort_order is not None:
        view.sort_order = body.sort_order
    if body.is_default is not None:
        view.is_default = body.is_default
    db.commit()
    db.refresh(view)
    return view


@router.delete("/views/{view_id}")
def delete_recipe_view(
    view_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    view = db.query(RecipeView).filter(
        RecipeView.id == view_id,
        RecipeView.user_id == current_user.id,
    ).first()
    if not view:
        raise HTTPException(status_code=404, detail="View not found")
    db.delete(view)
    db.commit()
    return {"message": "View deleted"}

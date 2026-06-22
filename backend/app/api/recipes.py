from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import (
    Recipe, RecipeVersion, MaltBillItem, HopScheduleItem,
    YeastSelection, WaterProfile, InventoryItem, AuditLog,
    User, RoleEnum,
)
from app.schemas.recipe import (
    RecipeCreate, RecipeUpdate, RecipeResponse,
    RecipeVersionCreate, RecipeVersionResponse,
    MaltBillItemCreate, MaltBillItemResponse,
    HopScheduleItemCreate, HopScheduleItemResponse,
    YeastSelectionCreate, YeastSelectionResponse,
    WaterProfileCreate, WaterProfileResponse,
    RecipeCalculationResult, RecipeListResponse,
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
    diff = {
        "version_a": _build_version_response(v1).model_dump(),
        "version_b": _build_version_response(v2).model_dump(),
        "changes": {},
    }
    if v1.target_volume_liters != v2.target_volume_liters:
        diff["changes"]["target_volume_liters"] = {
            "from": v1.target_volume_liters,
            "to": v2.target_volume_liters,
        }
    if v1.malt_bill != v2.malt_bill:
        diff["changes"]["malt_bill"] = {
            "version_a_count": len(v1.malt_bill),
            "version_b_count": len(v2.malt_bill),
        }
    if v1.hop_schedule != v2.hop_schedule:
        diff["changes"]["hop_schedule"] = {
            "version_a_count": len(v1.hop_schedule),
            "version_b_count": len(v2.hop_schedule),
        }
    if v1.yeast_selections != v2.yeast_selections:
        diff["changes"]["yeast"] = {
            "version_a": [y.strain_name for y in v1.yeast_selections],
            "version_b": [y.strain_name for y in v2.yeast_selections],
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

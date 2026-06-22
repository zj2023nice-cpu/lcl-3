import math
from typing import Optional

from app.schemas.recipe import (
    RecipeVersionCreate,
    RecipeCalculationResult,
    MaltBillItemCreate,
    HopScheduleItemCreate,
    WaterProfileCreate,
)


def calculate_og(malt_bill_items: list[MaltBillItemCreate], target_volume: float, efficiency: float = 0.75) -> float:
    if target_volume <= 0:
        return 1.0
    total_gravity = 0.0
    for item in malt_bill_items:
        potential = item.potential_yield if item.potential_yield else 0.0
        total_gravity += item.weight_kg * potential * efficiency
    return 1.0 + total_gravity / target_volume / 1000


def calculate_fg(og: float, yeast_attenuation: float = 0.75) -> float:
    return og - (og - 1.0) * yeast_attenuation


def calculate_abv(og: float, fg: float) -> float:
    return (og - fg) * 131.25


def calculate_ibu(hop_schedule: list[HopScheduleItemCreate], og: float, target_volume: float) -> float:
    if target_volume <= 0:
        return 0.0
    total_ibu = 0.0
    for hop in hop_schedule:
        if hop.addition_type.value == "dry_hop":
            continue
        aa = hop.aa_percent if hop.aa_percent else 0.0
        time_min = hop.add_time_minutes if hop.add_time_minutes else 0.0
        utilization = 1.65 * (0.000125 ** (og - 1.0)) * (1.0 - math.exp(-0.04 * time_min)) / 4.15
        if hop.addition_type.value == "whirlpool":
            utilization *= 0.1
        ibu = (hop.weight_g * aa * utilization * 7490) / (target_volume * 10)
        total_ibu += ibu
    return total_ibu


def calculate_srm(malt_bill_items: list[MaltBillItemCreate], target_volume: float) -> float:
    if target_volume <= 0:
        return 0.0
    total_mcu = 0.0
    for item in malt_bill_items:
        lovibond = 3.0
        if hasattr(item, "lovibond") and item.lovibond:
            lovibond = item.lovibond
        total_mcu += item.weight_kg * lovibond * 2.2 / target_volume
    return total_mcu * 0.378


def calculate_water_adjustment(water_profile: WaterProfileCreate, target_style: Optional[str] = None) -> dict:
    style = target_style or water_profile.target_style or ""
    adjustments = {
        "gypsum_g": 0.0,
        "cacl2_g": 0.0,
        "epsom_g": 0.0,
        "nacl_g": 0.0,
    }
    style_profiles = {
        "pale_ale": {"so4": 300, "cl": 50, "so4_cl_ratio": 5.0},
        "ipa": {"so4": 350, "cl": 40, "so4_cl_ratio": 7.0},
        "stout": {"so4": 50, "cl": 100, "so4_cl_ratio": 0.5},
        "porter": {"so4": 60, "cl": 90, "so4_cl_ratio": 0.7},
        "pilsner": {"so4": 30, "cl": 5, "so4_cl_ratio": 1.5},
        "wheat": {"so4": 20, "cl": 30, "so4_cl_ratio": 0.6},
        "belgian": {"so4": 60, "cl": 80, "so4_cl_ratio": 0.8},
    }
    key = style.lower().replace(" ", "_") if style else ""
    profile = style_profiles.get(key)
    if not profile:
        return adjustments
    source_so4 = water_profile.source_so4 or 0.0
    source_cl = water_profile.source_cl or 0.0
    source_ca = water_profile.source_ca or 0.0
    so4_needed = max(0.0, profile["so4"] - source_so4)
    cl_needed = max(0.0, profile["cl"] - source_cl)
    if so4_needed > 0:
        gypsum_needed = so4_needed / 400.0 * 1.0
        ca_from_gypsum = gypsum_needed * 0.233
        if source_ca + ca_from_gypsum < 150:
            adjustments["gypsum_g"] = round(gypsum_needed, 1)
        else:
            epsom_needed = so4_needed / 400.0 * 1.0
            adjustments["epsom_g"] = round(epsom_needed, 1)
    if cl_needed > 0:
        cacl2_needed = cl_needed / 300.0 * 1.0
        ca_from_cacl2 = cacl2_needed * 0.272
        if source_ca + ca_from_cacl2 < 150:
            adjustments["cacl2_g"] = round(cacl2_needed, 1)
        else:
            nacl_needed = cl_needed / 600.0 * 1.0
            adjustments["nacl_g"] = round(nacl_needed, 1)
    return adjustments


def calculate_recipe(recipe_version_data: RecipeVersionCreate) -> RecipeCalculationResult:
    og = calculate_og(recipe_version_data.malt_bill, recipe_version_data.target_volume_liters)
    fg = calculate_fg(og)
    abv = calculate_abv(og, fg)
    ibu = calculate_ibu(recipe_version_data.hop_schedule, og, recipe_version_data.target_volume_liters)
    srm = calculate_srm(recipe_version_data.malt_bill, recipe_version_data.target_volume_liters)
    return RecipeCalculationResult(
        estimated_og=round(og, 4),
        estimated_fg=round(fg, 4),
        estimated_abv=round(abv, 2),
        estimated_ibu=round(ibu, 1),
        estimated_srm=round(srm, 1),
    )

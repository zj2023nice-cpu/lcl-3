from typing import Optional
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom
from app.models import RecipeVersion, MaltBillItem, HopScheduleItem, YeastSelection, WaterProfile


def _add_text(parent: Element, tag: str, text: Optional[str]) -> Element:
    el = SubElement(parent, tag)
    if text is not None:
        el.text = str(text)
    return el


def export_recipe_to_beerxml(recipe_name: str, version: RecipeVersion) -> str:
    recipes = Element("RECIPES")
    recipe = SubElement(recipes, "RECIPE")

    _add_text(recipe, "NAME", recipe_name)
    _add_text(recipe, "TYPE", "All Grain")
    _add_text(recipe, "BATCH_SIZE", str(version.target_volume_liters))
    _add_text(recipe, "BOIL_SIZE", str(version.target_volume_liters * 1.15 if version.target_volume_liters else 57.5))
    _add_text(recipe, "BOIL_TIME", "60")
    _add_text(recipe, "EFFICIENCY", "75")

    if version.notes:
        _add_text(recipe, "NOTES", version.notes)

    fermentables = SubElement(recipe, "FERMENTABLES")
    for item in version.malt_bill or []:
        f = SubElement(fermentables, "FERMENTABLE")
        name = getattr(item.inventory_item, "name", None) if getattr(item, "inventory_item", None) else None
        _add_text(f, "NAME", name or f"Malt {item.id}")
        _add_text(f, "TYPE", "Grain")
        _add_text(f, "AMOUNT", str(item.weight_kg))
        yield_pct = round((item.potential_yield or 385) / 3.84, 1) if item.potential_yield else 75.0
        _add_text(f, "YIELD", str(yield_pct))
        _add_text(f, "COLOR", "3.0")

    hops = SubElement(recipe, "HOPS")
    for hop in version.hop_schedule or []:
        h = SubElement(hops, "HOP")
        name = getattr(hop.inventory_item, "name", None) if getattr(hop, "inventory_item", None) else None
        _add_text(h, "NAME", name or f"Hop {hop.id}")
        _add_text(h, "AMOUNT", str(hop.weight_g / 1000.0 if hop.weight_g else 0.0))
        _add_text(h, "ALPHA", str(hop.aa_percent or 0.0))
        use_map = {
            "boil_start": "Boil",
            "boil": "Boil",
            "whirlpool": "Aroma",
            "dry_hop": "Dry Hop",
        }
        add_type = hop.addition_type.value if hop.addition_type else "boil"
        _add_text(h, "USE", use_map.get(add_type, "Boil"))
        _add_text(h, "TIME", str(hop.add_time_minutes or 0.0))
        _add_text(h, "FORM", "Pellet")

    yeasts = SubElement(recipe, "YEASTS")
    for y in version.yeast_selections or []:
        yeast_el = SubElement(yeasts, "YEAST")
        _add_text(yeast_el, "NAME", y.strain_name)
        _add_text(yeast_el, "TYPE", "Ale")
        _add_text(yeast_el, "FORM", "Liquid")
        _add_text(yeast_el, "AMOUNT", str(y.cell_count or 100.0))
        _add_text(yeast_el, "ATTENUATION", str(y.pitch_rate or 75.0))

    waters = SubElement(recipe, "WATERS")
    for wp in version.water_profiles or []:
        w = SubElement(waters, "WATER")
        _add_text(w, "NAME", wp.target_style or "Water Profile")
        _add_text(w, "AMOUNT", str(version.target_volume_liters or 50.0))
        _add_text(w, "CALCIUM", str(wp.source_ca or 0.0))
        _add_text(w, "MAGNESIUM", str(wp.source_mg or 0.0))
        _add_text(w, "SODIUM", str(wp.source_na or 0.0))
        _add_text(w, "SULFATE", str(wp.source_so4 or 0.0))
        _add_text(w, "CHLORIDE", str(wp.source_cl or 0.0))
        _add_text(w, "BICARBONATE", str(wp.source_hco3 or 0.0))

    style = SubElement(recipe, "STYLE")
    _add_text(style, "NAME", version.water_profiles[0].target_style if version.water_profiles else "Custom Ale")
    _add_text(style, "CATEGORY", "Ale")
    _add_text(style, "VERSION", "1")

    rough = tostring(recipes, encoding="unicode")
    parsed = minidom.parseString(rough)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + parsed.toprettyxml(indent="  ", encoding=None)

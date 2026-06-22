import math
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, extract
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import (
    Batch, BatchStatusEnum, BrewLogEntry, BrewStageEnum,
    InventoryItem, Recipe, RecipeVersion, TastingNote, User, RoleEnum,
    MaltBillItem, HopScheduleItem, YeastSelection,
)
from app.schemas.tasting import (
    TastingTrendResponse, TastingTrendPoint,
    TastingAnomalyResponse, TastingAnomaly,
    TastingCorrelationResponse, CorrelationResult,
    MaterialUsage, ProcessParams,
)
from app.services import batch_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    twelve_months_ago = datetime.utcnow() - timedelta(days=365)
    query = db.query(Batch).filter(Batch.created_at >= twelve_months_ago)
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.join(Batch.recipe_version).join(
            RecipeVersion.recipe
        ).filter(Recipe.brewery_id == current_user.brewery_id)
    batches = query.all()
    total = len(batches)
    completed = [b for b in batches if b.status == BatchStatusEnum.completed]
    success_count = 0
    for b in completed:
        result = batch_service.calculate_batch_metrics(db, b.id)
        if result.actual_abv is not None:
            success_count += 1
    success_rate = round(success_count / total * 100, 1) if total > 0 else 0.0

    monthly = []
    for i in range(12):
        month_date = datetime.utcnow().replace(day=1) - timedelta(days=i * 30)
        year = month_date.year
        month = month_date.month
        month_batches = [
            b for b in batches
            if b.created_at and b.created_at.year == year and b.created_at.month == month
        ]
        month_completed = [b for b in month_batches if b.status == BatchStatusEnum.completed]
        month_success = 0
        for b in month_completed:
            result = batch_service.calculate_batch_metrics(db, b.id)
            if result.actual_abv is not None:
                month_success += 1
        month_rate = round(month_success / len(month_batches) * 100, 1) if month_batches else 0.0
        monthly.append({
            "year": year,
            "month": month,
            "label": f"{year}-{month:02d}",
            "total": len(month_batches),
            "success_count": month_success,
            "success_rate": month_rate,
        })
    monthly.reverse()

    active = len([b for b in batches if b.status in (BatchStatusEnum.fermenting, BatchStatusEnum.conditioning, BatchStatusEnum.boiling, BatchStatusEnum.mashing)])
    stalled_count = 0
    for b in batches:
        if b.status in (BatchStatusEnum.fermenting, BatchStatusEnum.conditioning) and batch_service.detect_stalled_fermentation(db, b.id):
            stalled_count += 1

    return {
        "total": total,
        "success_rate": success_rate,
        "active_count": active,
        "stalled_count": stalled_count,
        "monthly": monthly,
    }


@router.get("/consumption")
def get_consumption(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    twelve_months_ago = datetime.utcnow() - timedelta(days=365)
    query = db.query(InventoryItem)
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.filter(InventoryItem.brewery_id == current_user.brewery_id)
    items = query.all()
    consumption_by_type = {}
    for item in items:
        type_key = item.type.value if item.type else "other"
        if type_key not in consumption_by_type:
            consumption_by_type[type_key] = {"type": type_key, "total_quantity": 0.0, "unit": item.unit}
        consumption_by_type[type_key]["total_quantity"] += item.quantity
    return list(consumption_by_type.values())


@router.get("/top-recipes")
def get_top_recipes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(
        Recipe.id, Recipe.name, func.count(Batch.id).label("batch_count")
    ).join(RecipeVersion, RecipeVersion.recipe_id == Recipe.id).join(
        Batch, Batch.recipe_version_id == RecipeVersion.id
    )
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.filter(Recipe.brewery_id == current_user.brewery_id)
    query = query.group_by(Recipe.id, Recipe.name).order_by(
        func.count(Batch.id).desc()
    ).limit(10)
    results = query.all()
    return [
        {"recipe_id": r.id, "recipe_name": r.name, "batch_count": r.batch_count}
        for r in results
    ]


@router.get("/stalled-batches")
def get_stalled_batches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Batch).filter(
        Batch.status.in_([BatchStatusEnum.fermenting, BatchStatusEnum.conditioning])
    )
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id:
        query = query.join(Batch.recipe_version).join(
            RecipeVersion.recipe
        ).filter(Recipe.brewery_id == current_user.brewery_id)
    batches = query.all()
    stalled = []
    for b in batches:
        if batch_service.detect_stalled_fermentation(db, b.id):
            recipe_name = None
            if b.recipe_version:
                recipe = db.query(Recipe).filter(Recipe.id == b.recipe_version.recipe_id).first()
                if recipe:
                    recipe_name = recipe.name
            stalled.append({
                "id": b.id,
                "batch_number": b.batch_number,
                "status": b.status.value,
                "recipe_name": recipe_name,
                "created_at": b.created_at,
            })
    return stalled


def _filter_by_brewery(query, current_user, join_batch=False):
    if current_user.role == RoleEnum.super_admin or not current_user.brewery_id:
        return query
    if join_batch:
        return query.join(TastingNote.batch).join(Batch.recipe_version).join(
            RecipeVersion.recipe
        ).filter(Recipe.brewery_id == current_user.brewery_id)
    return query


@router.get("/tasting-trend", response_model=TastingTrendResponse)
def get_tasting_trend(
    months: int = Query(6, ge=1, le=24),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start_date = datetime.utcnow() - timedelta(days=months * 30)
    query = db.query(TastingNote).filter(
        TastingNote.tasted_at >= start_date
    )
    query = _filter_by_brewery(query, current_user, join_batch=True)
    notes = query.order_by(TastingNote.tasted_at.asc()).all()

    trend = []
    category_values = {"appearance": [], "aroma": [], "flavor": [], "mouthfeel": [], "overall": []}
    for n in notes:
        if not n.tasted_at:
            continue
        batch = db.query(Batch).filter(Batch.id == n.batch_id).first()
        date_str = n.tasted_at.strftime("%Y-%m-%d")
        trend.append(TastingTrendPoint(
            date=date_str,
            tasting_id=n.id,
            batch_id=n.batch_id,
            batch_number=batch.batch_number if batch else f"#{n.batch_id}",
            appearance=n.appearance,
            aroma=n.aroma,
            flavor=n.flavor,
            mouthfeel=n.mouthfeel,
            overall=n.overall,
        ))
        if n.appearance is not None:
            category_values["appearance"].append(n.appearance)
        if n.aroma is not None:
            category_values["aroma"].append(n.aroma)
        if n.flavor is not None:
            category_values["flavor"].append(n.flavor)
        if n.mouthfeel is not None:
            category_values["mouthfeel"].append(n.mouthfeel)
        if n.overall is not None:
            category_values["overall"].append(n.overall)

    def _calc_stats(values):
        if not values:
            return {"count": 0, "mean": 0, "min": 0, "max": 0, "std": 0}
        n = len(values)
        mean = sum(values) / n
        variance = sum((v - mean) ** 2 for v in values) / n
        return {
            "count": n,
            "mean": round(mean, 2),
            "min": round(min(values), 2),
            "max": round(max(values), 2),
            "std": round(math.sqrt(variance), 2),
        }

    stats = {
        "total_count": len(trend),
        "categories": {
            k: _calc_stats(v) for k, v in category_values.items()
        },
    }

    return TastingTrendResponse(trend=trend, stats=stats)


@router.get("/tasting-anomalies", response_model=TastingAnomalyResponse)
def get_tasting_anomalies(
    months: int = Query(6, ge=1, le=24),
    z_threshold: float = Query(2.0, ge=1.0, le=4.0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start_date = datetime.utcnow() - timedelta(days=months * 30)
    query = db.query(TastingNote).filter(
        TastingNote.tasted_at >= start_date
    )
    query = _filter_by_brewery(query, current_user, join_batch=True)
    notes = query.order_by(TastingNote.tasted_at.desc()).all()

    categories = ["appearance", "aroma", "flavor", "mouthfeel", "overall"]
    cat_values = {c: [] for c in categories}
    cat_notes = {c: [] for c in categories}

    for n in notes:
        for c in categories:
            v = getattr(n, c)
            if v is not None:
                cat_values[c].append(v)
                cat_notes[c].append(n)

    def _mean_std(values):
        if len(values) < 2:
            return None, None
        n = len(values)
        m = sum(values) / n
        var = sum((x - m) ** 2 for x in values) / n
        std = math.sqrt(var)
        return m, std

    anomalies = []
    anomaly_counts = {"low": 0, "high": 0, "total": 0}
    severity_counts = {"mild": 0, "moderate": 0, "severe": 0}
    category_anomaly_counts = {c: 0 for c in categories}

    for c in categories:
        values = cat_values[c]
        m, std = _mean_std(values)
        if m is None or std == 0 or std is None:
            continue
        for idx, v in enumerate(values):
            z = (v - m) / std if std else 0
            if abs(z) >= z_threshold:
                n = cat_notes[c][idx]
                batch = db.query(Batch).filter(Batch.id == n.batch_id).first()
                severity = "mild" if abs(z) < 2.5 else ("moderate" if abs(z) < 3 else "severe")
                if z < 0:
                    anomaly_counts["low"] += 1
                else:
                    anomaly_counts["high"] += 1
                anomaly_counts["total"] += 1
                severity_counts[severity] += 1
                category_anomaly_counts[c] += 1
                anomalies.append(TastingAnomaly(
                    tasting_id=n.id,
                    batch_id=n.batch_id,
                    batch_number=batch.batch_number if batch else f"#{n.batch_id}",
                    date=n.tasted_at.strftime("%Y-%m-%d") if n.tasted_at else "",
                    category=c,
                    score=v,
                    mean=round(m, 2),
                    std=round(std, 2),
                    z_score=round(z, 2),
                    severity=severity,
                    comment=n.comment,
                ))

    summary = {
        "threshold": z_threshold,
        "counts": anomaly_counts,
        "severity": severity_counts,
        "by_category": category_anomaly_counts,
    }

    return TastingAnomalyResponse(anomalies=anomalies, summary=summary)


def _get_material_usage(db, version_id):
    if not version_id:
        return MaterialUsage(
            total_malt_kg=0.0, total_hop_g=0.0,
            yeast_strains=[],
            malt_items=[], hop_items=[],
        )
    malts = db.query(MaltBillItem).filter(MaltBillItem.version_id == version_id).all()
    hops = db.query(HopScheduleItem).filter(HopScheduleItem.version_id == version_id).all()
    yeasts = db.query(YeastSelection).filter(YeastSelection.version_id == version_id).all()
    return MaterialUsage(
        total_malt_kg=round(sum(m.weight_kg or 0 for m in malts), 2),
        total_hop_g=round(sum(h.weight_g or 0 for h in hops), 2),
        yeast_strains=[y.strain_name for y in yeasts],
        malt_items=[{"name": m.name, "weight_kg": m.weight_kg} for m in malts],
        hop_items=[{"name": h.name, "weight_g": h.weight_g, "addition_type": h.addition_type.value} for h in hops],
    )


def _get_process_params(db, batch_id):
    logs = db.query(BrewLogEntry).filter(BrewLogEntry.batch_id == batch_id).all()
    stage_groups = {"mash": [], "boil": [], "ferment": [], "primary": []}
    for log in logs:
        s = log.stage.value if log.stage else ""
        if s in ("mash", "sparge"):
            stage_groups["mash"].append(log)
        elif s == "boil":
            stage_groups["boil"].append(log)
        elif s in ("ferment", "primary", "dry_hop", "cold_crash"):
            stage_groups["ferment"].append(log)
    def _avg(field, items):
        vals = [getattr(i, field) for i in items if getattr(i, field) is not None]
        return round(sum(vals) / len(vals), 2) if vals else None
    gravities = [log.gravity for log in logs if log.gravity is not None]
    return ProcessParams(
        mash_temp_avg=_avg("temperature", stage_groups["mash"]),
        mash_ph_avg=_avg("ph", stage_groups["mash"]),
        boil_temp_avg=_avg("temperature", stage_groups["boil"]),
        ferment_temp_avg=_avg("temperature", stage_groups["ferment"]),
        ferment_gravity_start=gravities[0] if len(gravities) >= 1 else None,
        ferment_gravity_end=gravities[-1] if len(gravities) >= 2 else None,
        abv_actual=None,
        log_entries_count=len(logs),
    )


def _pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx = sum(x) / n
    my = sum(y) / n
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    dx = math.sqrt(sum((xi - mx) ** 2 for xi in x))
    dy = math.sqrt(sum((yi - my) ** 2 for yi in y))
    if dx == 0 or dy == 0:
        return None
    r = num / (dx * dy)
    return round(r, 4)


def _strength_label(r):
    a = abs(r)
    if a >= 0.7:
        return "strong"
    elif a >= 0.4:
        return "moderate"
    elif a >= 0.2:
        return "weak"
    return "negligible"


@router.get("/tasting-correlation", response_model=TastingCorrelationResponse)
def get_tasting_correlation(
    target_category: str = Query("overall", regex="^(appearance|aroma|flavor|mouthfeel|overall)$"),
    months: int = Query(12, ge=1, le=36),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start_date = datetime.utcnow() - timedelta(days=months * 30)
    query = db.query(TastingNote).filter(
        TastingNote.tasted_at >= start_date
    )
    query = _filter_by_brewery(query, current_user, join_batch=True)
    notes = query.order_by(TastingNote.tasted_at.asc()).all()

    samples = []
    for n in notes:
        score = getattr(n, target_category)
        if score is None:
            continue
        batch = db.query(Batch).filter(Batch.id == n.batch_id).first()
        if not batch:
            continue
        version_id = batch.recipe_version_id
        materials = _get_material_usage(db, version_id)
        process = _get_process_params(db, batch.id)
        metrics = batch_service.calculate_batch_metrics(db, batch.id)
        if metrics and metrics.actual_abv:
            process.abv_actual = metrics.actual_abv
        samples.append({
            "tasting_id": n.id,
            "batch_id": n.batch_id,
            "score": score,
            "materials": materials,
            "process": process,
            "target_volume": batch.target_volume_liters,
        })

    n_samples = len(samples)
    if n_samples < 3:
        return TastingCorrelationResponse(
            target_category=target_category,
            correlations=[],
            sample_size=n_samples,
            insights=[f"样本数量不足（{n_samples}条），至少需要3条数据才能进行相关性分析"],
        )

    scores = [s["score"] for s in samples]

    factors = []

    factors.append({
        "name": "麦芽总用量(kg/100L)",
        "category": "原料",
        "values": [round(s["materials"].total_malt_kg / (s["target_volume"] or 1) * 100, 2) for s in samples],
    })
    factors.append({
        "name": "酒花总用量(g/100L)",
        "category": "原料",
        "values": [round(s["materials"].total_hop_g / (s["target_volume"] or 1) * 100, 2) for s in samples],
    })
    factors.append({
        "name": "麦芽种类数",
        "category": "原料",
        "values": [len(s["materials"].malt_items) for s in samples],
    })
    factors.append({
        "name": "酒花种类数",
        "category": "原料",
        "values": [len(s["materials"].hop_items) for s in samples],
    })
    factors.append({
        "name": "糖化平均温度(°C)",
        "category": "工艺",
        "values": [s["process"].mash_temp_avg or 0 for s in samples],
    })
    factors.append({
        "name": "糖化平均pH",
        "category": "工艺",
        "values": [s["process"].mash_ph_avg or 0 for s in samples],
    })
    factors.append({
        "name": "煮沸平均温度(°C)",
        "category": "工艺",
        "values": [s["process"].boil_temp_avg or 0 for s in samples],
    })
    factors.append({
        "name": "发酵平均温度(°C)",
        "category": "工艺",
        "values": [s["process"].ferment_temp_avg or 0 for s in samples],
    })
    factors.append({
        "name": "实际ABV(%)",
        "category": "工艺",
        "values": [s["process"].abv_actual or 0 for s in samples],
    })
    factors.append({
        "name": "酿造日志记录数",
        "category": "工艺",
        "values": [s["process"].log_entries_count for s in samples],
    })

    correlations = []
    for f in factors:
        valid_pairs = [(v, s) for v, s in zip(f["values"], scores) if v is not None and v != 0]
        if len(valid_pairs) < 3:
            continue
        xs = [p[0] for p in valid_pairs]
        ys = [p[1] for p in valid_pairs]
        r = _pearson(xs, ys)
        if r is None:
            continue
        direction = "正相关" if r > 0 else "负相关"
        correlations.append(CorrelationResult(
            factor_name=f["name"],
            factor_category=f["category"],
            correlation=r,
            p_value=None,
            direction=direction,
            strength=_strength_label(r),
            sample_count=len(valid_pairs),
        ))

    correlations.sort(key=lambda c: abs(c.correlation), reverse=True)

    insights = []
    category_map = {
        "appearance": "外观", "aroma": "香气", "flavor": "风味",
        "mouthfeel": "口感", "overall": "综合评分",
    }
    top_pos = [c for c in correlations if c.correlation > 0.3]
    top_neg = [c for c in correlations if c.correlation < -0.3]
    if top_pos:
        names = "、".join([f"{c.factor_name}(r={c.correlation})" for c in top_pos[:3]])
        insights.append(f"与{category_map[target_category]}正相关较强的因素有：{names}")
    if top_neg:
        names = "、".join([f"{c.factor_name}(r={c.correlation})" for c in top_neg[:3]])
        insights.append(f"与{category_map[target_category]}负相关较强的因素有：{names}")
    if not top_pos and not top_neg:
        insights.append("未发现显著相关因素，建议积累更多数据后再分析")
    strong = [c for c in correlations if c.strength in ("strong", "moderate")]
    if strong:
        for c in strong[:2]:
            if c.direction == "正相关" and c.correlation > 0.5:
                insights.append(f"建议：可适当提高{c.factor_name}以改善{category_map[target_category]}")
            elif c.direction == "负相关" and c.correlation < -0.5:
                insights.append(f"建议：可适当降低{c.factor_name}以改善{category_map[target_category]}")

    return TastingCorrelationResponse(
        target_category=target_category,
        correlations=correlations,
        sample_size=n_samples,
        insights=insights,
    )

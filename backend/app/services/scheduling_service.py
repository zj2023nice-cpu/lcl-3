from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from collections import defaultdict

from sqlalchemy.orm import Session, joinedload

from app.models import (
    Batch, BatchStatusEnum, Equipment, EquipmentStatusEnum,
    RecipeVersion, Recipe, EquipmentTypeEnum, User, RoleEnum,
)
from app.schemas.scheduling import (
    ScheduleCheckRequest, ConflictInfo, ConflictBatchInfo,
    ConflictTypeEnum, AlternativeSchedule, ScheduleRecommendation,
    GanttChartData, GanttResource, GanttTask, CapacityForecast,
    CapacityBottleneck, EquipmentScheduleResponse,
)


DEFAULT_FERMENTATION_DAYS = 14
DEFAULT_CONDITIONING_DAYS = 7
CLEANING_HOURS = 4
BOTTLENECK_THRESHOLD = 80


def _get_fermentation_period(
    db: Session, recipe_version_id: int
) -> Tuple[int, int]:
    rv = db.query(RecipeVersion).filter(
        RecipeVersion.id == recipe_version_id
    ).first()
    if rv:
        return (
            rv.fermentation_days or DEFAULT_FERMENTATION_DAYS,
            rv.conditioning_days or DEFAULT_CONDITIONING_DAYS,
        )
    return DEFAULT_FERMENTATION_DAYS, DEFAULT_CONDITIONING_DAYS


def _calculate_schedule_end(
    scheduled_start: datetime,
    fermentation_days: int,
    conditioning_days: int,
) -> datetime:
    total_days = fermentation_days + conditioning_days
    return scheduled_start + timedelta(days=total_days) + timedelta(hours=CLEANING_HOURS)


def _get_brewery_equipment(
    db: Session, user: User
) -> List[Equipment]:
    query = db.query(Equipment).filter(
        Equipment.is_active == True,
    )
    if user.role != RoleEnum.super_admin and user.brewery_id:
        query = query.filter(Equipment.brewery_id == user.brewery_id)
    return query.order_by(Equipment.type, Equipment.name).all()


def _get_scheduled_batches(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    brewery_id: Optional[int] = None,
    exclude_batch_id: Optional[int] = None,
) -> List[Batch]:
    query = db.query(Batch).options(
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe),
        joinedload(Batch.equipment),
    ).filter(
        Batch.scheduled_start.isnot(None),
        Batch.scheduled_end.isnot(None),
        Batch.status.notin_([
            BatchStatusEnum.completed,
            BatchStatusEnum.archived,
        ]),
        Batch.scheduled_start <= end_date,
        Batch.scheduled_end >= start_date,
    )
    if exclude_batch_id:
        query = query.filter(Batch.id != exclude_batch_id)
    if brewery_id:
        query = query.join(Batch.recipe_version).join(RecipeVersion.recipe).filter(
            Recipe.brewery_id == brewery_id
        )
    return query.order_by(Batch.scheduled_start).all()


def _check_time_overlap(
    start1: datetime, end1: datetime,
    start2: datetime, end2: datetime,
) -> bool:
    return start1 < end2 and end1 > start2


def _check_capacity(
    equipment_capacity: float,
    target_volume: float,
) -> bool:
    return target_volume <= equipment_capacity


def check_schedule_conflicts(
    db: Session,
    request: ScheduleCheckRequest,
    user: User,
) -> ConflictInfo:
    conflicts: List[ConflictBatchInfo] = []
    conflicting_equipment_ids: List[int] = []

    scheduled_start = request.scheduled_start or datetime.utcnow()
    fermentation_days, conditioning_days = _get_fermentation_period(
        db, request.recipe_version_id
    )
    scheduled_end = request.scheduled_end or _calculate_schedule_end(
        scheduled_start, fermentation_days, conditioning_days
    )

    brewery_id = None
    if user.role != RoleEnum.super_admin:
        brewery_id = user.brewery_id

    equipment_list: List[Equipment] = []
    if request.equipment_id:
        equipment = db.query(Equipment).filter(
            Equipment.id == request.equipment_id,
            Equipment.is_active == True,
        ).first()
        if equipment:
            equipment_list = [equipment]
    else:
        equipment_list = _get_brewery_equipment(db, user)

    for equipment in equipment_list:
        if equipment.status != EquipmentStatusEnum.available:
            conflicts.append(ConflictBatchInfo(
                batch_id=0,
                batch_number="SYSTEM",
                recipe_name=f"设备{equipment.name}当前不可用",
                scheduled_start=scheduled_start,
                scheduled_end=scheduled_end,
                target_volume_liters=request.target_volume_liters,
                conflict_type=ConflictTypeEnum.equipment_unavailable,
            ))
            if equipment.id not in conflicting_equipment_ids:
                conflicting_equipment_ids.append(equipment.id)
            continue

        if not _check_capacity(equipment.capacity_liters, request.target_volume_liters):
            conflicts.append(ConflictBatchInfo(
                batch_id=0,
                batch_number="SYSTEM",
                recipe_name=f"设备{equipment.name}容量不足",
                scheduled_start=scheduled_start,
                scheduled_end=scheduled_end,
                target_volume_liters=request.target_volume_liters,
                conflict_type=ConflictTypeEnum.capacity_exceeded,
            ))
            if equipment.id not in conflicting_equipment_ids:
                conflicting_equipment_ids.append(equipment.id)
            continue

        scheduled_batches = _get_scheduled_batches(
            db, scheduled_start, scheduled_end,
            brewery_id=brewery_id,
            exclude_batch_id=request.exclude_batch_id,
        )

        for batch in scheduled_batches:
            if batch.equipment_id != equipment.id:
                continue

            if _check_time_overlap(
                scheduled_start, scheduled_end,
                batch.scheduled_start, batch.scheduled_end,
            ):
                recipe_name = None
                if batch.recipe_version and batch.recipe_version.recipe:
                    recipe_name = batch.recipe_version.recipe.name

                conflicts.append(ConflictBatchInfo(
                    batch_id=batch.id,
                    batch_number=batch.batch_number,
                    recipe_name=recipe_name,
                    scheduled_start=batch.scheduled_start,
                    scheduled_end=batch.scheduled_end,
                    target_volume_liters=batch.target_volume_liters,
                    conflict_type=ConflictTypeEnum.time_overlap,
                ))
                if equipment.id not in conflicting_equipment_ids:
                    conflicting_equipment_ids.append(equipment.id)

    return ConflictInfo(
        has_conflict=len(conflicts) > 0,
        conflicts=conflicts,
        conflicting_equipment_ids=conflicting_equipment_ids,
    )


def find_alternative_schedules(
    db: Session,
    request: ScheduleCheckRequest,
    user: User,
    max_alternatives: int = 5,
    search_days: int = 30,
) -> List[AlternativeSchedule]:
    alternatives: List[AlternativeSchedule] = []

    preferred_start = request.scheduled_start or datetime.utcnow()
    fermentation_days, conditioning_days = _get_fermentation_period(
        db, request.recipe_version_id
    )
    total_duration_days = fermentation_days + conditioning_days

    brewery_id = None
    if user.role != RoleEnum.super_admin:
        brewery_id = user.brewery_id

    equipment_list = _get_brewery_equipment(db, user)
    suitable_equipment = [
        eq for eq in equipment_list
        if eq.status == EquipmentStatusEnum.available
        and eq.capacity_liters >= request.target_volume_liters
        and eq.type in [EquipmentTypeEnum.fermenter, EquipmentTypeEnum.bright_tank]
    ]

    search_start = preferred_start.replace(minute=0, second=0, microsecond=0)
    search_end = search_start + timedelta(days=search_days)

    for equipment in suitable_equipment:
        scheduled_batches = _get_scheduled_batches(
            db, search_start, search_end,
            brewery_id=brewery_id,
            exclude_batch_id=request.exclude_batch_id,
        )

        equipment_batches = sorted(
            [b for b in scheduled_batches if b.equipment_id == equipment.id],
            key=lambda b: b.scheduled_start
        )

        candidate_times: List[datetime] = []

        first_possible = search_start
        if equipment_batches:
            first_batch = equipment_batches[0]
            if first_possible < first_batch.scheduled_start:
                gap_end = first_batch.scheduled_start
                gap_duration = (gap_end - first_possible).total_seconds() / 3600 / 24
                if gap_duration >= total_duration_days:
                    candidate_times.append(first_possible)

        for i in range(len(equipment_batches)):
            current_end = equipment_batches[i].scheduled_end + timedelta(hours=CLEANING_HOURS)

            if i < len(equipment_batches) - 1:
                next_start = equipment_batches[i + 1].scheduled_start
                gap_duration = (next_start - current_end).total_seconds() / 3600 / 24
                if gap_duration >= total_duration_days:
                    candidate_times.append(current_end)
            else:
                if current_end <= search_end:
                    candidate_times.append(current_end)

        for candidate_start in candidate_times:
            candidate_end = _calculate_schedule_end(
                candidate_start, fermentation_days, conditioning_days
            )

            if candidate_end > search_end:
                continue

            wait_hours = (candidate_start - preferred_start).total_seconds() / 3600
            if wait_hours < 0:
                wait_hours = 0

            utilization = (request.target_volume_liters / equipment.capacity_liters) * 100

            score = (
                (100 - wait_hours * 0.5)
                + utilization * 0.3
            )
            score = max(0, min(100, score))

            alternatives.append(AlternativeSchedule(
                equipment_id=equipment.id,
                equipment_name=equipment.name,
                equipment_type=equipment.type.value,
                scheduled_start=candidate_start,
                scheduled_end=candidate_end,
                capacity_liters=equipment.capacity_liters,
                utilization_percent=round(utilization, 1),
                wait_hours=round(wait_hours, 1),
                score=round(score, 1),
            ))

    alternatives.sort(key=lambda a: a.score, reverse=True)
    return alternatives[:max_alternatives]


def get_schedule_recommendation(
    db: Session,
    request: ScheduleCheckRequest,
    user: User,
) -> ScheduleRecommendation:
    conflict_info = check_schedule_conflicts(db, request, user)

    if not conflict_info.has_conflict and request.equipment_id:
        equipment = db.query(Equipment).filter(
            Equipment.id == request.equipment_id
        ).first()
        if equipment:
            scheduled_start = request.scheduled_start or datetime.utcnow()
            fermentation_days, conditioning_days = _get_fermentation_period(
                db, request.recipe_version_id
            )
            scheduled_end = request.scheduled_end or _calculate_schedule_end(
                scheduled_start, fermentation_days, conditioning_days
            )
            utilization = (request.target_volume_liters / equipment.capacity_liters) * 100
            optimal = AlternativeSchedule(
                equipment_id=equipment.id,
                equipment_name=equipment.name,
                equipment_type=equipment.type.value,
                scheduled_start=scheduled_start,
                scheduled_end=scheduled_end,
                capacity_liters=equipment.capacity_liters,
                utilization_percent=round(utilization, 1),
                wait_hours=0,
                score=100.0,
            )
            return ScheduleRecommendation(
                has_conflict=False,
                conflicts=[],
                alternatives=[],
                optimal_schedule=optimal,
            )

    alternatives = find_alternative_schedules(db, request, user)
    optimal = alternatives[0] if alternatives else None

    return ScheduleRecommendation(
        has_conflict=conflict_info.has_conflict,
        conflicts=conflict_info.conflicts,
        alternatives=alternatives,
        optimal_schedule=optimal,
    )


def get_gantt_chart_data(
    db: Session,
    user: User,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> GanttChartData:
    now = datetime.utcnow()
    if not start_date:
        start_date = now - timedelta(days=3)
    if not end_date:
        end_date = now + timedelta(days=14)

    brewery_id = None
    if user.role != RoleEnum.super_admin:
        brewery_id = user.brewery_id

    equipment_list = _get_brewery_equipment(db, user)
    scheduled_batches = _get_scheduled_batches(
        db, start_date, end_date, brewery_id=brewery_id
    )

    equipment_batches = defaultdict(list)
    for batch in scheduled_batches:
        if batch.equipment_id:
            equipment_batches[batch.equipment_id].append(batch)

    resources: List[GanttResource] = []
    for equipment in equipment_list:
        tasks: List[GanttTask] = []

        for batch in equipment_batches.get(equipment.id, []):
            recipe_name = None
            if batch.recipe_version and batch.recipe_version.recipe:
                recipe_name = batch.recipe_version.recipe.name

            progress = 0.0
            if batch.status == BatchStatusEnum.completed:
                progress = 100.0
            elif batch.scheduled_start and batch.scheduled_end:
                total_duration = (batch.scheduled_end - batch.scheduled_start).total_seconds()
                elapsed = (now - batch.scheduled_start).total_seconds()
                if total_duration > 0:
                    progress = max(0, min(100, (elapsed / total_duration) * 100))

            task = GanttTask(
                id=f"batch-{batch.id}",
                task=batch.batch_number,
                batch_id=batch.id,
                batch_number=batch.batch_number,
                recipe_name=recipe_name,
                start=batch.scheduled_start,
                end=batch.scheduled_end,
                progress=round(progress, 1),
                status=batch.status.value,
                target_volume_liters=batch.target_volume_liters,
                equipment_id=equipment.id,
                equipment_name=equipment.name,
            )
            tasks.append(task)

        resource = GanttResource(
            id=equipment.id,
            name=equipment.name,
            type=equipment.type.value,
            capacity_liters=equipment.capacity_liters,
            status=equipment.status.value,
            tasks=tasks,
        )
        resources.append(resource)

    return GanttChartData(
        resources=resources,
        time_start=start_date,
        time_end=end_date,
    )


def get_capacity_forecast(
    db: Session,
    user: User,
    forecast_days: int = 7,
) -> CapacityForecast:
    now = datetime.utcnow()
    start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = start_date + timedelta(days=forecast_days)

    brewery_id = None
    if user.role != RoleEnum.super_admin:
        brewery_id = user.brewery_id

    equipment_list = _get_brewery_equipment(db, user)
    scheduled_batches = _get_scheduled_batches(
        db, start_date, end_date, brewery_id=brewery_id
    )

    bottlenecks: List[CapacityBottleneck] = []
    total_utilization = 0.0
    utilization_count = 0
    peak_utilization = 0.0
    peak_utilization_date: Optional[datetime] = None

    for day_offset in range(forecast_days):
        day_start = start_date + timedelta(days=day_offset)
        day_end = day_start + timedelta(days=1)

        for equipment in equipment_list:
            if equipment.type not in [
                EquipmentTypeEnum.fermenter,
                EquipmentTypeEnum.bright_tank,
                EquipmentTypeEnum.brew_house,
            ]:
                continue

            day_batches = [
                b for b in scheduled_batches
                if b.equipment_id == equipment.id
                and _check_time_overlap(day_start, day_end, b.scheduled_start, b.scheduled_end)
            ]

            occupied_hours = 0.0
            max_batch_capacity = 0.0
            for batch in day_batches:
                overlap_start = max(day_start, batch.scheduled_start)
                overlap_end = min(day_end, batch.scheduled_end)
                overlap_hours = (overlap_end - overlap_start).total_seconds() / 3600
                occupied_hours += overlap_hours
                if batch.target_volume_liters > max_batch_capacity:
                    max_batch_capacity = batch.target_volume_liters

            utilization = (occupied_hours / 24.0) * 100
            utilization = min(100, utilization)

            is_bottleneck = utilization >= BOTTLENECK_THRESHOLD

            bottleneck = CapacityBottleneck(
                date=day_start,
                equipment_id=equipment.id,
                equipment_name=equipment.name,
                equipment_type=equipment.type.value,
                utilization_percent=round(utilization, 1),
                scheduled_batches=len(day_batches),
                total_capacity_liters=equipment.capacity_liters,
                used_capacity_liters=round(max_batch_capacity, 1),
                is_bottleneck=is_bottleneck,
            )
            bottlenecks.append(bottleneck)

            total_utilization += utilization
            utilization_count += 1

            if utilization > peak_utilization:
                peak_utilization = utilization
                peak_utilization_date = day_start

    overall_utilization = (
        round(total_utilization / utilization_count, 1)
        if utilization_count > 0 else 0.0
    )

    recommendations: List[str] = []
    bottleneck_equipment = set()
    for bn in bottlenecks:
        if bn.is_bottleneck:
            bottleneck_equipment.add(bn.equipment_name)

    if bottleneck_equipment:
        recommendations.append(
            f"以下设备存在产能瓶颈: {', '.join(bottleneck_equipment)}，建议考虑错峰排产或增加设备"
        )

    if overall_utilization > 70:
        recommendations.append(
            f"整体设备利用率较高 ({overall_utilization}%)，建议提前规划未来订单排期"
        )

    if peak_utilization >= 90 and peak_utilization_date:
        recommendations.append(
            f"预计 {peak_utilization_date.strftime('%Y-%m-%d')} 设备利用率将达到 {peak_utilization:.1f}%，请提前协调资源"
        )

    if not bottleneck_equipment and overall_utilization < 50:
        recommendations.append(
            f"当前设备利用率较低 ({overall_utilization}%)，可考虑承接更多订单"
        )

    return CapacityForecast(
        forecast_days=forecast_days,
        bottlenecks=bottlenecks,
        overall_utilization=overall_utilization,
        peak_utilization_date=peak_utilization_date,
        peak_utilization=round(peak_utilization, 1),
        recommendations=recommendations,
    )


def get_equipment_schedule(
    db: Session,
    equipment_id: int,
    user: User,
) -> Optional[EquipmentScheduleResponse]:
    equipment = db.query(Equipment).filter(
        Equipment.id == equipment_id,
        Equipment.is_active == True,
    ).first()

    if not equipment:
        return None

    if user.role != RoleEnum.super_admin and user.brewery_id != equipment.brewery_id:
        return None

    now = datetime.utcnow()
    future_batches = db.query(Batch).options(
        joinedload(Batch.recipe_version).joinedload(RecipeVersion.recipe),
    ).filter(
        Batch.equipment_id == equipment_id,
        Batch.scheduled_end.isnot(None),
        Batch.scheduled_end >= now,
        Batch.status.notin_([
            BatchStatusEnum.completed,
            BatchStatusEnum.archived,
        ]),
    ).order_by(Batch.scheduled_start).all()

    current_batch = None
    upcoming_batches = []
    next_available_time = now

    for batch in future_batches:
        recipe_name = None
        if batch.recipe_version and batch.recipe_version.recipe:
            recipe_name = batch.recipe_version.recipe.name

        batch_info = {
            "batch_id": batch.id,
            "batch_number": batch.batch_number,
            "recipe_name": recipe_name,
            "scheduled_start": batch.scheduled_start,
            "scheduled_end": batch.scheduled_end,
            "target_volume_liters": batch.target_volume_liters,
            "status": batch.status.value,
        }

        if batch.scheduled_start <= now <= batch.scheduled_end:
            current_batch = batch_info
        else:
            upcoming_batches.append(batch_info)

        if batch.scheduled_end > next_available_time:
            next_available_time = batch.scheduled_end + timedelta(hours=CLEANING_HOURS)

    is_available = (
        equipment.status == EquipmentStatusEnum.available
        and current_batch is None
    )

    return EquipmentScheduleResponse(
        equipment_id=equipment.id,
        equipment_name=equipment.name,
        equipment_type=equipment.type.value,
        capacity_liters=equipment.capacity_liters,
        status=equipment.status.value,
        is_available=is_available,
        next_available_time=next_available_time if not is_available else now,
        current_batch=current_batch,
        upcoming_batches=upcoming_batches,
    )


def update_batch_schedule(
    db: Session,
    batch_id: int,
    equipment_id: Optional[int],
    scheduled_start: Optional[datetime],
    scheduled_end: Optional[datetime],
    user: User,
) -> Optional[Batch]:
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        return None

    if equipment_id is not None:
        equipment = db.query(Equipment).filter(
            Equipment.id == equipment_id,
            Equipment.is_active == True,
        ).first()
        if not equipment:
            return None
        batch.equipment_id = equipment_id

    if scheduled_start is not None:
        batch.scheduled_start = scheduled_start

    if scheduled_end is not None:
        batch.scheduled_end = scheduled_end
    elif scheduled_start is not None:
        fermentation_days, conditioning_days = _get_fermentation_period(
            db, batch.recipe_version_id
        )
        batch.scheduled_end = _calculate_schedule_end(
            scheduled_start, fermentation_days, conditioning_days
        )

    batch.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(batch)
    return batch

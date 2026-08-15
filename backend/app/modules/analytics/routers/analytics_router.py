from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_permission
from app.modules.forest.models import Forest
from app.modules.incident.models import Incident, IncidentStatus, IncidentCategory

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/kpis")
async def get_kpis(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("analytics:read")),
):
    total = (await db.execute(select(func.count(Incident.id)))).scalar_one()
    critical = (await db.execute(
        select(func.count(Incident.id)).where(Incident.is_critical == True)  # noqa: E712
    )).scalar_one()
    resolved = (await db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.RESOLVED)
    )).scalar_one()
    pending = (await db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.PENDING)
    )).scalar_one()

    return {"total": total, "critical": critical, "resolved": resolved, "pending": pending}


@router.get("/monthly-trend")
async def get_monthly_trend(
    year: int = Query(default_factory=lambda: datetime.now().year),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("analytics:read")),
):
    critical_case = case((Incident.is_critical == True, 1), else_=0)  # noqa: E712
    resolved_case = case((Incident.status == IncidentStatus.RESOLVED, 1), else_=0)

    result = await db.execute(
        select(
            func.extract("month", Incident.created_at).label("month"),
            func.count(Incident.id).label("total"),
            func.sum(critical_case).label("critical"),
            func.sum(resolved_case).label("resolved"),
        )
        .where(func.extract("year", Incident.created_at) == year)
        .group_by("month")
        .order_by("month")
    )
    rows = {int(r.month): r for r in result.all()}
    return [
        {
            "month": m,
            "total": rows[m].total if m in rows else 0,
            "critical": int(rows[m].critical) if m in rows else 0,
            "resolved": int(rows[m].resolved) if m in rows else 0,
        }
        for m in range(1, 13)
    ]


@router.get("/by-category")
async def get_by_category(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("analytics:read")),
):
    result = await db.execute(
        select(Incident.category, func.count(Incident.id).label("total")).group_by(Incident.category)
    )
    return [{"category": cat, "total": total} for cat, total in result.all()]


@router.get("/top-agents")
async def get_top_agents(
    limit: int = 3,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("analytics:read")),
):
    resolved_case = case((Incident.status == IncidentStatus.RESOLVED, 1), else_=0)
    result = await db.execute(
        select(
            Incident.agent_id,
            Incident.agent_name,
            func.count(Incident.id).label("total"),
            func.sum(resolved_case).label("resolved"),
        )
        .group_by(Incident.agent_id, Incident.agent_name)
        .order_by(func.count(Incident.id).desc())
        .limit(limit)
    )
    return [
        {"agent_id": a, "agent_name": n, "total": total, "resolved": int(resolved)}
        for a, n, total, resolved in result.all()
    ]


@router.get("/top-forests")
async def get_top_forests(
    limit: int = 3,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("analytics:read")),
):
    critical_case = case((Incident.is_critical == True, 1), else_=0)  # noqa: E712
    result = await db.execute(
        select(
            Incident.forest_id,
            Forest.name,
            func.count(Incident.id).label("total"),
            func.sum(critical_case).label("critical"),
        )
        .join(Forest, Forest.id == Incident.forest_id)
        .where(Incident.forest_id.is_not(None))
        .group_by(Incident.forest_id, Forest.name)
        .order_by(func.count(Incident.id).desc())
        .limit(limit)
    )
    return [
        {"forest_id": f, "forest_name": name, "total": total, "critical": int(critical)}
        for f, name, total, critical in result.all()
    ]

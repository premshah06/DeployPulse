from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.db.postgres import get_db
from backend.api.models.alert import AlertORM, AlertResponse

router = APIRouter()


@router.get("/api/alerts", response_model=list[AlertResponse])
async def list_alerts(
    deployment_id: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    alert_type: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if deployment_id:
        filters.append(AlertORM.deployment_id == deployment_id)
    if severity:
        filters.append(AlertORM.severity == severity)
    if alert_type:
        filters.append(AlertORM.alert_type == alert_type)

    from sqlalchemy import and_
    stmt = (
        select(AlertORM)
        .where(and_(*filters) if filters else True)
        .order_by(desc(AlertORM.created_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    alerts = result.scalars().all()
    return [AlertResponse.model_validate(a) for a in alerts]

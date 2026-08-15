from datetime import datetime

from pydantic import BaseModel
from typing import Optional
from app.modules.incident.models import IncidentCategory, IncidentStatus, GeoEnrichmentStatus

class IncidentCreate(BaseModel):
    category: IncidentCategory
    description: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    forest_id: Optional[int] = None
    is_critical: bool = False

class IncidentResponse(BaseModel):
    id: int
    agent_id: int
    agent_name: str
    category: IncidentCategory
    description: str
    image_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    forest_id: Optional[int] = None
    forest_name: Optional[str] = None
    geo_enrichment_status: GeoEnrichmentStatus
    supervisor_comment: Optional[str] = None
    supervisor_id: Optional[int] = None
    supervisor_name: Optional[str] = None
    status: IncidentStatus
    is_critical: bool
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class IncidentStatusUpdate(BaseModel):
    status: Optional[IncidentStatus] = None
    supervisor_comment: Optional[str] = None
    # Lets a supervisor/admin manually classify an incident that the
    # geo-enrichment worker never managed to attach to a forest
    # (geo_enrichment_status = pending/not_found, forest_id = NULL).
    forest_id: Optional[int] = None
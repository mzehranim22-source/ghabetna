import enum
from typing import Any
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import String,Text,Enum as SAEnum,Integer,func,Float
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GeoEnrichmentStatus(str, enum.Enum):
    PENDING   = "pending"
    ENRICHED  = "enriched"
    NOT_FOUND = "not_found"

class IncidentCategory(str,enum.Enum):
    FEU = "feu"
    COUPE_ILLEGALE = "coupe_illegale"
    REFUGE_SUSPECT = "refuge_suspect"
    TRAFIC = "trafic"
    DECHET = "dechet"
    MALADIE = "maladie"
    AUTRE = "autre"

class IncidentStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"

class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Who reported it
    agent_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(200), nullable=False)

    # What it is
    category: Mapped[IncidentCategory] = mapped_column(
        SAEnum(IncidentCategory, name="incidentcategory", values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Where it is (PostGIS point + human-readable copies)
    location: Mapped[Any] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True),
        nullable=True
    )
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Organisational context (plain int — pas de FK inter-module ; la notion
    # de "parcelle" a été retirée : il n'y a jamais eu de table Parcelle en
    # base, seul le rattachement à une forêt est géré)
    forest_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    forest_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    geo_enrichment_status: Mapped[GeoEnrichmentStatus] = mapped_column(
        SAEnum(GeoEnrichmentStatus, name="geoenrichmentstatus",
               values_callable=lambda x: [e.value for e in x]),
        default=GeoEnrichmentStatus.PENDING,
        server_default="pending",
        nullable=False,
    )

    # Lifecycle
    status: Mapped[IncidentStatus] = mapped_column(
        SAEnum(IncidentStatus, name="incidentstatus", values_callable=lambda x: [e.value for e in x]),
        default=IncidentStatus.PENDING,
        server_default="pending"
    )
    is_critical: Mapped[bool] = mapped_column(default=False)

    # Supervisor add-on's
    supervisor_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    supervisor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    supervisor_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now(), onupdate=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
        default=None
    )
import os
import uuid
from datetime import datetime
from typing import Optional

from geoalchemy2.functions import ST_SetSRID, ST_MakePoint
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_permission, get_current_user_payload
from app.modules.incident.geo_enrichment import enqueue_incident
from app.modules.incident.models import Incident, IncidentCategory, IncidentStatus, GeoEnrichmentStatus
from app.modules.incident.schemas import IncidentResponse, IncidentStatusUpdate

router = APIRouter(prefix="/incidents", tags=["Incidents"])


def _incident_scope_filter(payload: dict):
    """
    Filtre SQL commun à GET /incidents (liste). Restreint les résultats
    selon le rôle déduit du contenu du JWT :
      - Superviseur (forest_ids non vide) -> ses forêts assignées + les
        incidents pas encore rattachés à une forêt (forest_id NULL), pour
        qu'il puisse les classer.
      - Agent (forest_id singulier) -> sa forêt, ses propres incidents
        (peu importe la forêt), et les incidents non classés.
      - Admin / rôle sans restriction de forêt -> None (pas de filtre).
    """
    forest_ids: list[int] = payload.get("forest_ids") or []
    forest_id = payload.get("forest_id")

    if forest_ids:
        return or_(Incident.forest_id.in_(forest_ids), Incident.forest_id.is_(None))

    if forest_id is not None:
        try:
            user_id = int(payload["sub"])
        except (KeyError, ValueError):
            user_id = None
        conditions = [Incident.forest_id == forest_id, Incident.forest_id.is_(None)]
        if user_id is not None:
            conditions.append(Incident.agent_id == user_id)
        return or_(*conditions)

    return None  # admin (ou rôle sans forest_id/forest_ids) -> accès total


def _can_access_incident(payload: dict, incident: Incident) -> bool:
    """Même règle que _incident_scope_filter, mais appliquée à un incident déjà chargé
    (utilisé par GET /incidents/{id} et PATCH /incidents/{id})."""
    forest_ids: list[int] = payload.get("forest_ids") or []
    forest_id = payload.get("forest_id")

    if forest_ids:
        return incident.forest_id in forest_ids or incident.forest_id is None

    if forest_id is not None:
        try:
            user_id = int(payload["sub"])
        except (KeyError, ValueError):
            user_id = None
        return (
            incident.forest_id == forest_id
            or incident.forest_id is None
            or (user_id is not None and incident.agent_id == user_id)
        )

    return True  # admin


# Formats d'image acceptés, détectés par leur CONTENU (magic bytes) et non par
# le nom de fichier / Content-Type envoyés par le client (falsifiables : un
# « .html » servi par /uploads serait une faille XSS).
def _detect_image_ext(data: bytes) -> Optional[str]:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[4:8] == b"ftyp" and data[8:12] in (
        b"heic", b"heix", b"hevc", b"mif1", b"msf1", b"heif",
    ):
        return ".heic"
    return None


async def _save_image(file: UploadFile, agent_id: int) -> str:
    """Valide (présence, taille, format réel) puis enregistre la photo."""
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="La photo est obligatoire")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Photo trop volumineuse (maximum {settings.MAX_IMAGE_SIZE_MB} Mo)",
        )
    ext = _detect_image_ext(data)
    if ext is None:
        raise HTTPException(
            status_code=400,
            detail="Format de photo non supporté (JPEG, PNG, WEBP, GIF ou HEIC)",
        )

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    filename = f"{agent_id}_{uuid.uuid4().hex}{ext}"
    path = os.path.join(settings.UPLOAD_DIR, filename)
    with open(path, "wb") as buffer:
        buffer.write(data)
    return f"/uploads/{filename}"


# Agent endpoints
@router.post("", response_model=IncidentResponse, status_code=201,
             dependencies=[Depends(require_permission("incident:create"))])
async def create_incident(
    category: IncidentCategory = Form(...),
    description: str = Form(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    forest_id: Optional[int] = Form(None),
    is_critical: bool = Form(False),
    # Déclaré Optional pour pouvoir renvoyer un message clair (400) plutôt que
    # l'erreur de validation 422 brute de FastAPI quand la photo est absente.
    image: Optional[UploadFile] = File(None),
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db),
):
    description = description.strip()
    if not description:
        raise HTTPException(status_code=400, detail="La description est obligatoire")

    # La photo est OBLIGATOIRE pour signaler un incident.
    if image is None or not image.filename:
        raise HTTPException(status_code=400, detail="La photo est obligatoire")
    image_url = await _save_image(image, int(payload["sub"]))

    location = None
    if latitude is not None and longitude is not None:
        location = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)

    incident = Incident(
        agent_id=int(payload["sub"]),
        agent_name=payload.get("full_name", ""),
        category=category,
        description=description,
        image_url=image_url,
        location=location,
        latitude=latitude,
        longitude=longitude,
        forest_id=forest_id,
        is_critical=is_critical,
    )
    db.add(incident)
    await db.commit()
    await db.refresh(incident)

    # ── Publie la tâche de géo-enrichissement (traitée en arrière-plan) ──────
    if incident.latitude is not None and incident.longitude is not None:
        await enqueue_incident(incident.id, incident.latitude, incident.longitude)

    return incident


@router.get("/mine", response_model=list[IncidentResponse],
            dependencies=[Depends(require_permission("incident:read"))])
async def my_incidents(
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Incident)
        .where(Incident.agent_id == int(payload["sub"]))
        .order_by(Incident.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{incident_id}", response_model=IncidentResponse,
            dependencies=[Depends(require_permission("incident:read"))])
async def get_incident(
    incident_id: int,
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if not _can_access_incident(payload, incident):
        # 404 plutôt que 403 : on ne révèle pas qu'un incident hors scope existe.
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


# Admin/supervisor endpoints
@router.get("", response_model=list[IncidentResponse],
            dependencies=[Depends(require_permission("incident:read"))])
async def list_all_incidents(
    status: Optional[IncidentStatus] = None,
    category: Optional[IncidentCategory] = None,
    forest_id: Optional[int] = None,
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    # ── Scope à la forêt/aux forêts de l'appelant ────────────────────────────
    # NOTE: un incident démarre avec forest_id = NULL et ne l'obtient qu'une
    # fois que le worker de géo-enrichissement (voir geo_enrichment.py) a
    # rattaché son point GPS à une forêt. Si ça échoue (point hors de toute
    # forêt), l'incident reste NULL pour toujours — et `forest_id.in_(...)`
    # ne matche jamais NULL en SQL, donc il disparaîtrait silencieusement de
    # la liste de CHAQUE superviseur tout en étant compté dans le total
    # global de /analytics/kpis. On affiche donc aussi les incidents non
    # classés aux appelants scopés, pour un tri manuel (un
    # superviseur/admin peut leur attacher une forêt via PATCH
    # /incidents/{id}) plutôt que de les faire disparaître.
    scope_filter = _incident_scope_filter(payload)
    if scope_filter is not None:
        filters.append(scope_filter)

    if status:
        filters.append(Incident.status == status)
    if category:
        filters.append(Incident.category == category)
    if forest_id:
        # On n'honore le paramètre forest_id que s'il est dans le scope de
        # l'appelant, pour qu'un superviseur/agent ne puisse pas sortir de
        # son périmètre en passant un forest_id arbitraire.
        token_forest_ids: list[int] = payload.get("forest_ids") or []
        token_forest_id = payload.get("forest_id")
        if token_forest_ids and forest_id not in token_forest_ids:
            return []  # forêt demandée hors du scope du superviseur
        if token_forest_id is not None and forest_id != token_forest_id:
            return []  # forêt demandée hors du scope de l'agent
        filters.append(Incident.forest_id == forest_id)

    q = select(Incident).order_by(Incident.created_at.desc())
    if filters:
        q = q.where(and_(*filters))
    result = await db.execute(q)
    return result.scalars().all()


# PATCH status (supervisor)
@router.patch("/{incident_id}", response_model=IncidentResponse,
              dependencies=[Depends(require_permission("incident:update"))])
async def update_incident_status(
    incident_id: int,
    body: IncidentStatusUpdate,
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if not _can_access_incident(payload, incident):
        raise HTTPException(status_code=404, detail="Incident not found")

    if (body.status == IncidentStatus.RESOLVED
            and incident.status != IncidentStatus.RESOLVED):
        incident.resolved_at = datetime.now()

    if body.forest_id is not None:
        incident.forest_id = body.forest_id
        incident.geo_enrichment_status = GeoEnrichmentStatus.ENRICHED

    if body.status is not None:
        incident.status = body.status
    if body.supervisor_comment:
        incident.supervisor_comment = body.supervisor_comment
    incident.supervisor_id = int(payload["sub"])
    incident.supervisor_name = payload.get("full_name", "")
    await db.commit()
    await db.refresh(incident)
    return incident

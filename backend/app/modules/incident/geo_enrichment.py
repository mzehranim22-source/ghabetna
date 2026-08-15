import asyncio
import json
import logging

from sqlalchemy import update

from app.core.database import AsyncSessionLocal
from app.core.redis_client import get_redis
from app.modules.forest.services.forest_service import find_forest_by_point
from app.modules.incident.models import Incident, GeoEnrichmentStatus

logger = logging.getLogger("geo_enrichment_worker")

QUEUE_KEY = "geo_enrich_queue"
BLOCK_TIMEOUT_S = 5  # secondes de blocage sur BRPOP avant de reboucler (permet un arrêt propre)


async def enqueue_incident(incident_id: int, lat: float, lng: float) -> None:
    """Publie une tâche de géo-enrichissement dans la file Redis."""
    redis = await get_redis()
    payload = json.dumps({"incident_id": incident_id, "lat": lat, "lng": lng})
    await redis.lpush(QUEUE_KEY, payload)


async def _enrich_one(incident_id: int, lat: float, lng: float) -> None:
    """Rattache l'incident à sa forêt (si trouvée) directement en base."""
    async with AsyncSessionLocal() as db:
        forest = await find_forest_by_point(lat, lng, db)

        if forest is None:
            logger.info(
                "Incident %d: point (%.6f, %.6f) hors de toute forêt — marqué NOT_FOUND.",
                incident_id, lat, lng,
            )
            await db.execute(
                update(Incident)
                .where(Incident.id == incident_id)
                .values(geo_enrichment_status=GeoEnrichmentStatus.NOT_FOUND)
            )
            await db.commit()
            return

        await db.execute(
            update(Incident)
            .where(Incident.id == incident_id)
            .values(
                forest_id=forest.id,
                forest_name=forest.name,
                geo_enrichment_status=GeoEnrichmentStatus.ENRICHED,
            )
        )
        await db.commit()

    logger.info("Incident %d enrichi → forest_id=%d", incident_id, forest.id)


async def run_worker_loop(stop_event: asyncio.Event | None = None) -> None:
    """
    Boucle principale du worker. S'arrête proprement quand stop_event est levé.
    Appelée depuis le lifespan de FastAPI comme une asyncio.Task.
    """
    stop_event = stop_event or asyncio.Event()
    logger.info("Geo-enrichment worker started.")
    redis = await get_redis()

    while not stop_event.is_set():
        # BRPOP bloque BLOCK_TIMEOUT_S secondes puis renvoie None (timeout).
        # Ça garde la boucle réactive à stop_event.
        item = await redis.brpop([QUEUE_KEY], timeout=BLOCK_TIMEOUT_S)

        if item is None:
            continue  # timeout — on vérifie stop_event et on reboucle

        _key, raw = item
        try:
            msg = json.loads(raw)
            incident_id: int = msg["incident_id"]
            lat: float = float(msg["lat"])
            lng: float = float(msg["lng"])
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            logger.error("Message malformé — ignoré: %s  erreur: %s", raw, exc)
            continue

        try:
            await _enrich_one(incident_id, lat, lng)
        except Exception:
            # On log et on continue — un échec d'enrichissement n'est pas fatal.
            logger.exception("Échec de l'enrichissement pour l'incident %d", incident_id)
            dead_letter_payload = json.dumps({
                "incident_id": incident_id, "lat": lat, "lng": lng
            })
            await redis.lpush("geo_enrich_dead_letter", dead_letter_payload)

    logger.info("Geo-enrichment worker stopped.")

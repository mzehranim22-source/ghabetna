import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.database import engine, Base
from app.core.redis_client import close_redis

# --- Import des modèles de TOUS les modules pour que Base.metadata les connaisse ---
from app.modules.auth import models as auth_models  # noqa: F401
from app.modules.forest import models as forest_models  # noqa: F401
from app.modules.incident import models as incident_models  # noqa: F401
from app.modules.analytics import models as analytics_models  # noqa: F401

# --- Routers ---
from app.modules.auth.routers.auth_router import router as auth_router
from app.modules.auth.routers.users_router import router as users_router
from app.modules.auth.routers.roles_router import router as roles_router
from app.modules.auth.routers.assignment_router import router as assignment_router
from app.modules.forest.routers.forest_router import router as forest_router
from app.modules.incident.routers.incident_router import router as incident_router
from app.modules.analytics.routers.analytics_router import router as analytics_router
from app.modules.analytics.routers.security_router import router as security_router
from app.modules.incident.geo_enrichment import run_worker_loop

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)
_worker_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Création des tables (dev). En production, préférer `alembic upgrade head`.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    global _worker_task
    _worker_task = asyncio.create_task(run_worker_loop())
    logger.info("Ghabetna backend started (monolithe modulaire, un seul processus).")

    yield

    if _worker_task:
        _worker_task.cancel()
    await close_redis()


app = FastAPI(
    title="Ghabetna API",
    description="Plateforme intelligente de surveillance et de signalement des incidents forestiers.",
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fichiers statiques (photos d'incidents) — avant partagés par volume Docker
# entre l'API Gateway et incident_service ; ici, un seul process, un seul dossier.
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# ── Montage des routers sous /api (mêmes chemins que ceux exposés par l'ancienne
#    API Gateway, pour ne rien changer côté Flutter) ─────────────────────────────
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(roles_router, prefix="/api")
app.include_router(assignment_router, prefix="/api")
app.include_router(forest_router, prefix="/api")
app.include_router(incident_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")

# Security router monté deux fois :
#   /api/analytics/security/...  -> dashboard Flutter (JWT)
#   /security/...                -> workflows n8n (X-Webhook-Secret), accès direct sans /api
app.include_router(security_router, prefix="/api/analytics")
app.include_router(security_router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "architecture": "monolithe modulaire"}

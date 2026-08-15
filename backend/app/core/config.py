import logging
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=env_path,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Base de données unique (remplace auth-db / forest-db / incident-db / analytics-db) ──
    DATABASE_URL: str
    DATABASE_URL_SYNC: str  # utilisée par Alembic (driver psycopg2, pas asyncpg)

    # ── Cache & file d'attente (géo-enrichissement asynchrone) ──
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── JWT (un seul secret pour tout le backend) ──
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Emails (activation de compte) ──
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_PORT: int = 587
    FRONTEND_URL: str = "http://localhost:3000"

    # ── Uploads (photos d'incidents) ──
    UPLOAD_DIR: str = "/uploads"
    MAX_IMAGE_SIZE_MB: int = 10

    # ── Intégrations externes (inchangées : n8n reste un outil externe, pas un microservice interne) ──
    N8N_WEBHOOK_URL: str = "http://n8n:5678/webhook/security-event"
    SECURITY_WEBHOOK_SECRET: str = "n8n_webhook_secret"


settings = Settings()  # type: ignore
logger.info(f"FRONTEND_URL: {settings.FRONTEND_URL}")

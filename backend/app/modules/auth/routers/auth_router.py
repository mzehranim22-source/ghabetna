from fastapi import Depends, APIRouter, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis_client import get_redis
from app.modules.auth.schemas import (
    LoginRequest, TokenResponse, RefreshRequest, ActivativateAccountRequest, AccessTokenResponse,
)
from app.modules.auth.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _get_client_ip(request: Request) -> str:
    """Extrait l'IP réelle. Avant : transmise par l'API Gateway via
    X-Forwarded-For. Maintenant : plus de gateway, mais Flutter (ou un
    reverse-proxy externe éventuel) peut toujours envoyer cet en-tête ;
    à défaut on retombe sur request.client.host."""
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    ip = _get_client_ip(request)
    access_token, refresh_token = await auth_service.login(data.email, data.password, ip, db, redis)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    access_token = await auth_service.refresh(data.refresh_token, db, redis)
    return AccessTokenResponse(access_token=access_token)


@router.post("/logout", status_code=204)
async def logout(data: RefreshRequest, redis=Depends(get_redis)):
    await auth_service.logout(data.refresh_token, redis)


@router.post("/activate", status_code=200)
async def activate(data: ActivativateAccountRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.activate_account(data.token, data.password, db)
    return {"message": "Account activated successfully"}

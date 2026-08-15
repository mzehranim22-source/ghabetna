from datetime import datetime, timedelta, timezone
import asyncio

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User, Role, supervisor_forest
from app.modules.auth.schemas import UserCreate, UserUpdate
from app.modules.auth.email_service import send_activation_email
from app.modules.auth.security_events import emit_security_event


async def create_user(data: UserCreate, db: AsyncSession) -> User:
    # --- 1. Vérifier les doublons d'email ---
    existing = await db.execute(select(User).where(User.email == data.email))
    existing_user = existing.scalar_one_or_none()
    if existing_user:
        if not existing_user.is_active and existing_user.hashed_password is None:
            token = existing_user.generate_activation_token()
            existing_user.activation_token_expires = datetime.now(timezone.utc) + timedelta(hours=48)
            await db.commit()
            await db.refresh(existing_user)
            try:
                await send_activation_email(existing_user.email, existing_user.full_name, token)
            except Exception as e:
                print(f"[WARN] Email sending failed: {e}")
            return existing_user
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in use")

    # --- 2. Vérifier les doublons de CIN ---
    if data.cin:  # ignore les chaînes vides ('' ou None) pour éviter les faux conflits
        cin_result = await db.execute(select(User).where(User.cin == data.cin))
        if cin_result.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="CIN already in use")

    # --- 3. Valider le rôle ---
    role_result = await db.execute(select(Role).where(Role.id == data.role_id))
    if not role_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role Not Found")

    # --- 4. Insertion avec filet de sécurité IntegrityError ---
    user = User(
        email=data.email,
        full_name=data.full_name,
        cin=data.cin or None,
        phone_number=data.phone_number or None,
        role_id=data.role_id,
    )
    token = user.generate_activation_token()
    user.activation_token_expires = datetime.now(timezone.utc) + timedelta(hours=48)

    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        err_str = str(exc.orig).lower()
        if "uq_users_cin" in err_str or "cin" in err_str:
            detail = "CIN already in use"
        elif "email" in err_str:
            detail = "Email already in use"
        else:
            detail = "A user with these details already exists"
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)

    await db.refresh(user)

    asyncio.create_task(emit_security_event(
        event="user_created", email=user.email, role="pending_activation", ip="admin_action", failed_attempts=0,
    ))

    try:
        await send_activation_email(user.email, user.full_name, token)
    except Exception as e:
        print(f"[WARN] Email sending failed: {e}")

    return user


async def get_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User))
    users = list(result.scalars().all())

    sf_result = await db.execute(select(supervisor_forest))
    forest_map: dict[int, list[int]] = {}
    for row in sf_result.fetchall():
        forest_map.setdefault(row.user_id, []).append(row.forest_id)

    for user in users:
        setattr(user, "forest_ids", forest_map.get(user.id, []))

    return users


async def get_user(user_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found")

    sf_result = await db.execute(
        select(supervisor_forest.c.forest_id).where(supervisor_forest.c.user_id == user_id)
    )
    setattr(user, "forest_ids", [row[0] for row in sf_result.fetchall()])

    return user


async def update_user(user_id: int, data: UserUpdate, db: AsyncSession) -> User:
    user = await get_user(user_id, db)
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role_id is not None:
        role_result = await db.execute(select(Role).where(Role.id == data.role_id))
        role = role_result.scalar_one_or_none()
        if not role:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role Not Found")
        user.role_id = data.role_id
    if data.cin is not None:
        user.cin = data.cin
    if data.phone_number is not None:
        user.phone_number = data.phone_number
    if data.is_active is not None:
        user.is_active = data.is_active
    await db.commit()
    await db.refresh(user)

    if data.role_id is not None:
        new_role_name = user.role.name if user.role else "unknown"
        asyncio.create_task(emit_security_event(
            event="role_change", email=user.email, role=new_role_name, ip="admin_action", failed_attempts=0,
        ))

    return user


async def delete_user(user_id: int, db: AsyncSession):
    user = await get_user(user_id, db)
    role_name = user.role.name if user.role else "unknown"
    # suppression douce (soft delete)
    user.is_active = False
    await db.commit()

    asyncio.create_task(emit_security_event(
        event="account_deactivated", email=user.email, role=role_name, ip="admin_action", failed_attempts=0,
    ))
from sqlalchemy import select, delete, insert
from fastapi import status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User, supervisor_forest
from app.modules.forest.models import Forest


async def _get_agent(user_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found")
    return user


async def _validate_forest(forest_id: int, db: AsyncSession) -> None:
    """Confirme que la forêt existe (remplace l'appel HTTP GET /forests-internal/{id})."""
    result = await db.execute(select(Forest.id).where(Forest.id == forest_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Forest {forest_id} Not Found")


async def get_agents_for_forest(forest_id: int, db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).where(User.forest_id == forest_id))
    return list(result.scalars().all())


async def get_supervisor_forest_ids(user_id: int, db: AsyncSession) -> list[int]:
    result = await db.execute(
        select(supervisor_forest.c.forest_id).where(supervisor_forest.c.user_id == user_id)
    )
    return list(result.scalars().all())


async def add_supervisor_forest(user_id: int, forest_id: int, db: AsyncSession) -> None:
    await db.execute(insert(supervisor_forest).values(user_id=user_id, forest_id=forest_id))
    await db.commit()


async def remove_supervisor_forest(user_id: int, forest_id: int, db: AsyncSession) -> None:
    await db.execute(
        delete(supervisor_forest).where(
            supervisor_forest.c.user_id == user_id,
            supervisor_forest.c.forest_id == forest_id,
        )
    )
    await db.commit()


async def remove_all_supervisor_forests(user_id: int, db: AsyncSession) -> None:
    await db.execute(delete(supervisor_forest).where(supervisor_forest.c.user_id == user_id))
    await db.commit()

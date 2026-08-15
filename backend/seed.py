import asyncio
import sys
import traceback

from app.core.database import AsyncSessionLocal, engine, Base
from app.core.password import hash_password
from app.core.rbac import DEFAULT_ROLES
from app.modules.auth.models import User, Role

# Import des modèles des autres modules pour que create_all les connaisse
from app.modules.forest import models as forest_models  # noqa: F401
from app.modules.incident import models as incident_models  # noqa: F401
from app.modules.analytics import models as analytics_models  # noqa: F401


def _log(msg: str) -> None:
    print(msg, flush=True)


async def seed() -> None:
    _log("=== Debut du seed ===")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    _log("Tables verifiees/creees (Base.metadata.create_all).")

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select

        role_ids: dict[str, int] = {}
        for role_data in DEFAULT_ROLES:
            result = await db.execute(select(Role).where(Role.name == role_data["name"]))
            role = result.scalar_one_or_none()
            if not role:
                role = Role(**role_data)
                db.add(role)
                await db.commit()
                await db.refresh(role)
                _log(f"[OK] Role cree : {role.name}")
            else:
                _log(f"[--] Role deja existant : {role.name}")
            role_ids[role.name] = role.id

        TEST_USERS = [
            ("admin@ghabetna.tn", "Administrateur Ghabetna", "Admin@123", "admin"),
            ("supervisor@ghabetna.tn", "Superviseur", "Supervisor@123", "superviseur"),
            ("agent@ghabetna.tn", "Agent", "Agent@123", "agent_forestier"),
        ]

        for email, full_name, password, role_name in TEST_USERS:
            result = await db.execute(select(User).where(User.email == email))
            if not result.scalar_one_or_none():
                user = User(
                    email=email,
                    full_name=full_name,
                    role_id=role_ids[role_name],
                    hashed_password=hash_password(password),
                    is_active=True,
                )
                db.add(user)
                await db.commit()
                _log(f"[OK] Compte {role_name} cree : {email} / {password}")
            else:
                _log(f"[--] Compte {email} deja existant, rien a faire.")

    _log("=== Fin du seed (succes) ===")


if __name__ == "__main__":
    try:
        asyncio.run(seed())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
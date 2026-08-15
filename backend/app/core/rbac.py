from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError

from app.core.security import decode_token

security = HTTPBearer()


# -------------------------------------------------------------------------
# 1. Liste figée de toutes les permissions valides dans l'application.
#    C'est la seule liste de référence : app.modules.auth.routers.roles_router
#    l'utilise pour refuser la création d'un rôle avec une permission inconnue.
# -------------------------------------------------------------------------
PERMISSIONS: set[str] = {
    "user:create", "user:read", "user:update", "user:delete",
    "role:create", "role:read", "role:update", "role:delete",
    "forest:create", "forest:read", "forest:update", "forest:delete",
    "assignment:create", "assignment:read", "assignment:delete",
    "incident:create", "incident:read", "incident:update", "incident:validate",
    "analytics:read",
}


# -------------------------------------------------------------------------
# 2. Rôles par défaut du projet (utilisés par seed.py pour peupler la base
#    au premier démarrage). Modifier ici change ce qui sera créé/rappelé
#    par `python seed.py` — ça ne modifie pas les rôles déjà en base.
# -------------------------------------------------------------------------
DEFAULT_ROLES: list[dict] = [
    {
        "name": "admin",
        "permissions": [
            "user:create", "user:read", "user:update", "user:delete",
            "role:create", "role:read", "role:update", "role:delete",
            "forest:create", "forest:read", "forest:update", "forest:delete",
            "assignment:create", "assignment:read", "assignment:delete",
            "incident:read", "incident:update",
            "analytics:read",
        ],
        "description": "Administrateur de la plateforme",
    },
    {
        "name": "superviseur",
        "permissions": [
            "incident:read", "incident:update",
            "forest:read",
        ],
        "description": "Superviseur opérationnel",
    },
    {
        "name": "agent_forestier",
        "permissions": ["incident:create", "incident:read"],
        "description": "Agent de terrain",
    },
]


# -------------------------------------------------------------------------
# 3. Dépendance FastAPI à mettre sur chaque route protégée.
#    Exemple d'utilisation dans un router :
#
#        @router.post("", dependencies=[Depends(require_permission("forest:create"))])
#        async def create_forest(...):
#            ...
# -------------------------------------------------------------------------
def require_permission(permission: str):
    """Vérifie que la permission donnée est bien présente dans le JWT du user."""

    async def checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        try:
            payload = decode_token(credentials.credentials)
            perms = payload.get("permissions", [])
            if permission not in perms:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions",
                )
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Token")

    return checker

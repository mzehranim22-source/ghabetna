from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_permission
from app.modules.auth.schemas import (
    AssignRequest, SupervisorAssignRequest, AssignmentResponse, SupervisorAssignmentResponse,
    UserWithRoleResponse,
)
from app.modules.auth.services import assignment_service as svc

router = APIRouter(prefix="/assignments", tags=["Assignments"])


@router.post("/agents/{user_id}", response_model=AssignmentResponse)
async def assign_agent_to_forest(
    user_id: int,
    data: AssignRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:create")),
):
    await svc._validate_forest(data.forest_id, db)
    user = await svc._get_agent(user_id, db)
    user.forest_id = data.forest_id
    await db.commit()
    await db.refresh(user)
    return AssignmentResponse(user_id=user.id, forest_id=user.forest_id)


@router.delete("/agents/{user_id}", status_code=204)
async def unassign_agent(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:delete")),
):
    user = await svc._get_agent(user_id, db)
    user.forest_id = None
    await db.commit()


@router.get("/forests/{forest_id}/agents", response_model=list[UserWithRoleResponse])
async def get_agents_for_forest(
    forest_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:read")),
):
    return await svc.get_agents_for_forest(forest_id, db)


@router.post("/supervisors/{user_id}", response_model=SupervisorAssignmentResponse)
async def assign_supervisor_to_forest(
    user_id: int,
    data: SupervisorAssignRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:create")),
):
    await svc._validate_forest(data.forest_id, db)
    await svc._get_agent(user_id, db)  # 404 si l'utilisateur n'existe pas
    await svc.add_supervisor_forest(user_id, data.forest_id, db)
    forest_ids = await svc.get_supervisor_forest_ids(user_id, db)
    return SupervisorAssignmentResponse(user_id=user_id, forest_ids=forest_ids)


@router.delete("/supervisors/{user_id}/forests/{forest_id}", response_model=SupervisorAssignmentResponse)
async def unassign_supervisor_from_forest(
    user_id: int,
    forest_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:delete")),
):
    await svc.remove_supervisor_forest(user_id, forest_id, db)
    forest_ids = await svc.get_supervisor_forest_ids(user_id, db)
    return SupervisorAssignmentResponse(user_id=user_id, forest_ids=forest_ids)


@router.delete("/supervisors/{user_id}/all", status_code=204)
async def unassign_supervisor_from_all(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:delete")),
):
    await svc.remove_all_supervisor_forests(user_id, db)


@router.get("/supervisors/{user_id}", response_model=SupervisorAssignmentResponse)
async def get_supervisor_forests(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_permission("assignment:read")),
):
    forest_ids = await svc.get_supervisor_forest_ids(user_id, db)
    return SupervisorAssignmentResponse(user_id=user_id, forest_ids=forest_ids)

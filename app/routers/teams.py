from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import (
    AlreadyMember,
    LastOwner,
    MemberNotFound,
    UserNotFound,
)
from app.core.permissions import require_permission
from app.models.team import Team, TeamMember
from app.models.user import User
from app.schemas.team import (
    MemberAdd,
    MemberRead,
    MemberRoleUpdate,
    TeamCreate,
    TeamRead,
    TeamSummary,
)
from app.services import team_service

router = APIRouter(prefix="/teams", tags=["teams"])

def _member_out(m: TeamMember) -> MemberRead:
    return MemberRead(user_id:m.user_id, email=m.user.email, role=m.role)


@router.post("", response_model=TeamRead, status_code=status.HTTP_201_CREATED)
async def create_team(
    data:TeamCreate,
    user: User = Depends(get_current_user),
    db:AsyncSession = Depends(get_db),
):
    return awiat team_service.create_team(db, user, data.name)

@router.get("/{team_id}", response_model=TeamRead)
async def get_team(
    team_id: UUID, 
    _: TeamMember = Depends(require_permission("team:read")),
)
    return await db.get(Team, team_id)

@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(
    team_id: UUID, 
    _: TeamMember = Depends(require_permission("team:delete")),
    db:AsyncSession = Depends(get_db),
)
    await team_service.delete_team(db, team_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{team_id}/members", response_model=list[MemberRead])
async def list_members(
    team_id: UUID, 
    _: TeamMember = Depends(require_permission("team:read")),
    db: AsyncSession = Depends(get_db)
):
    return [_member_out(m) for m in await team_service.list_members(db, team_id)]

@router.post("/{team_id}/members", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
async def add_member(
    team_id: UUID, 
    data: MemberAdd,
    _: TeamMember = Depends(require_permission("member:manage")),
    db:AsyncSession = Depends(get_db),
):
    try:
        member = await team_service.add_member(db, team_id, data.email, data.role)
    except UserNotFound:
        raise  HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    except AleadyMember:
        raise HTTPException(status.HTTP_409_CONFLICT, "User is already a member")
    return _member_out(member)

@router.patch("/{team_id}/members/{user_id}", response_model=MemberRead)
async def change_role(
    team_id: UUID, 
    user_id: UUID, 
    data: MemberRoleUpdate,
    _:TeamMember = Depends(require_permission("member:manage")),
    db:AsyncSession = Depends(get_db),
):
    try:
        member = await team_service.update_member_role(db, team_id, user_id, data.role)
    except MemberNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
     except LastOwner:
        raise HTTPException(status.HTTP_409_CONFLICT, "A team must keep at least one owner")
    return _member_out(member)


@router.delete("/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    team_id: uuid.UUID,
    user_id: uuid.UUID,
    _: TeamMember = Depends(require_permission("member:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        await team_service.remove_member(db, team_id, user_id)
    except MemberNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    except LastOwner:
        raise HTTPException(status.HTTP_409_CONFLICT, "A team must keep at least one owner")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
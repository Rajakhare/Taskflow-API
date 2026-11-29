import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AssigneeNotInTeam, TaskNotFound
from app.core.pagination import PaginationParams
from app.core.permissions import require_permission
from app.models.task import Priority, TaskStatus
from app.models.team import TeamMember
from app.schemas.task import TaskCreate, TaskPage, TaskRead, TaskUpdate
from app.services import task_service

router = APIRouter(prefix="/teams/{team_id}/tasks", tags=["tasks"])

NOT_IN_TEAM = "Assignee must be a member of the team"


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    team_id: uuid.UUID,
    data: TaskCreate,
    member: TeamMember = Depends(require_permission("task:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await task_service.create_task(db, team_id, member.user_id, data)
    except AssigneeNotInTeam:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, NOT_IN_TEAM)


@router.get("", response_model=TaskPage)
async def list_tasks(
    team_id: uuid.UUID,
    status_filter: TaskStatus | None = Query(None, alias="status"),
    priority: Priority | None = None,
    assignee_id: uuid.UUID | None = None,
    q: str | None = Query(None, max_length=100),
    sort: Literal["created_at", "due_date", "title"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    page: PaginationParams = Depends(),
    _: TeamMember = Depends(require_permission("task:read")),
    db: AsyncSession = Depends(get_db),
):
    items, total = await task_service.list_tasks(
        db,
        team_id,
        status=status_filter,
        priority=priority,
        assignee_id=assignee_id,
        q=q,
        sort=sort,
        order=order,
        limit=page.limit,
        offset=page.offset,
    )
    return TaskPage(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    team_id: uuid.UUID,
    task_id: uuid.UUID,
    _: TeamMember = Depends(require_permission("task:read")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await task_service.get_task(db, team_id, task_id)
    except TaskNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    team_id: uuid.UUID,
    task_id: uuid.UUID,
    data: TaskUpdate,
    _: TeamMember = Depends(require_permission("task:update")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await task_service.update_task(db, team_id, task_id, data)
    except TaskNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    except AssigneeNotInTeam:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, NOT_IN_TEAM)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    team_id: uuid.UUID,
    task_id: uuid.UUID,
    _: TeamMember = Depends(require_permission("task:delete")),
    db: AsyncSession = Depends(get_db),
):
    try:
        await task_service.delete_task(db, team_id, task_id)
    except TaskNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
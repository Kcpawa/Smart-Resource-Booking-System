from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from app.api.deps import DbSession, require_admin
from app.schemas import ErrorResponse, RoleCreate, RoleRead, RoleUpdate
from app.services.role_service import RoleService

router = APIRouter(dependencies=[Depends(require_admin)])

RoleId = Annotated[int, Path(ge=1, description="Role ID")]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Role not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Name taken / role in use"}}
SYSTEM = {422: {"model": ErrorResponse, "description": "Built-in roles cannot be changed"}}


def get_role_service(db: DbSession) -> RoleService:
    return RoleService(db)


Service = Annotated[RoleService, Depends(get_role_service)]


@router.get("", response_model=list[RoleRead], summary="List roles with user counts")
def list_roles(service: Service) -> list[RoleRead]:
    return service.list_all()


@router.post(
    "",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT,
    summary="Create a role",
)
def create_role(data: RoleCreate, service: Service) -> RoleRead:
    return service.read(service.create(data))


@router.get("/{role_id}", response_model=RoleRead, responses=NOT_FOUND, summary="Get a role")
def get_role(role_id: RoleId, service: Service) -> RoleRead:
    return service.read(service.get(role_id))


@router.patch(
    "/{role_id}",
    response_model=RoleRead,
    responses={**NOT_FOUND, **CONFLICT, **SYSTEM},
    summary="Rename a role",
)
def rename_role(role_id: RoleId, data: RoleUpdate, service: Service) -> RoleRead:
    return service.read(service.rename(role_id, data))


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT, **SYSTEM},
    summary="Delete an unused role",
)
def delete_role(role_id: RoleId, service: Service) -> None:
    service.delete(role_id)

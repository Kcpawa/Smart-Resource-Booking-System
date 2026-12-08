from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from app.api.deps import AdminUser, DbSession, get_current_user
from app.schemas import ErrorResponse, ResourceTypeCreate, ResourceTypeRead, ResourceTypeUpdate
from app.services.resource_type_service import ResourceTypeService

router = APIRouter(dependencies=[Depends(get_current_user)])

TypeId = Annotated[int, Path(ge=1, description="Resource type ID")]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Resource type not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Name taken / type in use"}}
ADMIN = {403: {"model": ErrorResponse, "description": "Admin only"}}


def get_service(db: DbSession) -> ResourceTypeService:
    return ResourceTypeService(db)


Service = Annotated[ResourceTypeService, Depends(get_service)]


@router.get("", response_model=list[ResourceTypeRead], summary="List resource types")
def list_types(service: Service) -> list[ResourceTypeRead]:
    return service.list_all()


@router.post(
    "",
    response_model=ResourceTypeRead,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT, **ADMIN},
    summary="Create a resource type (admin)",
)
def create_type(data: ResourceTypeCreate, service: Service, _: AdminUser) -> ResourceTypeRead:
    return service.read(service.create(data))


@router.get("/{type_id}", response_model=ResourceTypeRead, responses=NOT_FOUND, summary="Get a resource type")
def get_type(type_id: TypeId, service: Service) -> ResourceTypeRead:
    return service.read(service.get(type_id))


@router.patch(
    "/{type_id}",
    response_model=ResourceTypeRead,
    responses={**NOT_FOUND, **CONFLICT, **ADMIN},
    summary="Rename a resource type or change its icon (admin)",
)
def update_type(type_id: TypeId, data: ResourceTypeUpdate, service: Service, _: AdminUser) -> ResourceTypeRead:
    return service.read(service.update(type_id, data))


@router.delete(
    "/{type_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT, **ADMIN},
    summary="Delete an unused resource type (admin)",
)
def delete_type(type_id: TypeId, service: Service, _: AdminUser) -> None:
    service.delete(type_id)

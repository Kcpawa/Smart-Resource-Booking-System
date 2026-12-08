from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import AdminUser, CurrentUser, DbSession, PaginationDep, get_current_user
from app.schemas import (
    AvailabilityQuery,
    AvailabilityRead,
    ErrorResponse,
    Page,
    ResourceCreate,
    ResourceFilters,
    ResourceRead,
    ResourceStatusUpdate,
    ResourceUpdate,
)
from app.services.booking_service import BookingService
from app.services.resource_service import ResourceService

router = APIRouter(dependencies=[Depends(get_current_user)])

ResourceId = Annotated[int, Path(ge=1, description="Resource ID")]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Resource not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Conflict"}}
ADMIN_ONLY = {403: {"model": ErrorResponse, "description": "Admin role required"}}


def get_resource_service(db: DbSession) -> ResourceService:
    return ResourceService(db)


Service = Annotated[ResourceService, Depends(get_resource_service)]


@router.get("", response_model=Page[ResourceRead], summary="List resources")
def list_resources(
    service: Service,
    pagination: PaginationDep,
    filters: Annotated[ResourceFilters, Query()],
) -> Page[ResourceRead]:
    return service.search(filters, pagination)


@router.post(
    "",
    response_model=ResourceRead,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT, **ADMIN_ONLY},
    summary="Create a resource",
)
def create_resource(data: ResourceCreate, service: Service, _: AdminUser) -> ResourceRead:
    return ResourceRead.model_validate(service.create(data))


@router.get("/{resource_id}", response_model=ResourceRead, responses=NOT_FOUND, summary="Get a resource")
def get_resource(resource_id: ResourceId, service: Service) -> ResourceRead:
    return ResourceRead.model_validate(service.get(resource_id))


@router.patch(
    "/{resource_id}",
    response_model=ResourceRead,
    responses={**NOT_FOUND, **CONFLICT, **ADMIN_ONLY},
    summary="Update resource details",
)
def update_resource(
    resource_id: ResourceId, data: ResourceUpdate, service: Service, _: AdminUser
) -> ResourceRead:
    return ResourceRead.model_validate(service.update(resource_id, data))


@router.patch(
    "/{resource_id}/status",
    response_model=ResourceRead,
    responses={**NOT_FOUND, **ADMIN_ONLY},
    summary="Enable / disable a resource",
)
def set_resource_status(
    resource_id: ResourceId, data: ResourceStatusUpdate, service: Service, _: AdminUser
) -> ResourceRead:
    return ResourceRead.model_validate(service.set_status(resource_id, data.status))


@router.delete(
    "/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT, **ADMIN_ONLY},
    summary="Delete a resource without bookings",
)
def delete_resource(resource_id: ResourceId, service: Service, _: AdminUser) -> None:
    service.delete(resource_id)


@router.get(
    "/{resource_id}/availability",
    response_model=AvailabilityRead,
    responses=NOT_FOUND,
    summary="Booked time slots of a resource",
)
def resource_availability(
    resource_id: ResourceId,
    query: Annotated[AvailabilityQuery, Query()],
    service: Service,
    db: DbSession,
    user: CurrentUser,
) -> AvailabilityRead:
    resource = service.get(resource_id)
    return BookingService(db, actor=user).availability(resource, query)

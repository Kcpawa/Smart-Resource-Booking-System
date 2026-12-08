from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import AdminUser, CurrentUser, DbSession, PaginationDep
from app.schemas import (
    BookingCancel,
    BookingCreate,
    BookingFilters,
    BookingHistoryRead,
    BookingRead,
    BookingUpdate,
    ErrorResponse,
    Page,
)
from app.services.booking_service import BookingService

router = APIRouter()

BookingId = Annotated[int, Path(ge=1, description="Booking ID")]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Booking or resource not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Overlapping booking or concurrent edit"}}
RULE = {422: {"model": ErrorResponse, "description": "Validation or booking rule violation"}}


def get_booking_service(db: DbSession, user: CurrentUser) -> BookingService:
    return BookingService(db, actor=user)


Service = Annotated[BookingService, Depends(get_booking_service)]


@router.get("", response_model=Page[BookingRead], summary="List bookings (history included)")
def list_bookings(
    service: Service, pagination: PaginationDep, filters: Annotated[BookingFilters, Query()]
) -> Page[BookingRead]:
    return service.search(filters, pagination)


@router.post(
    "",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND, **CONFLICT, **RULE},
    summary="Book a resource",
)
def create_booking(data: BookingCreate, service: Service) -> BookingRead:
    return BookingRead.model_validate(service.create(data))


@router.get("/{booking_id}", response_model=BookingRead, responses=NOT_FOUND, summary="Get a booking")
def get_booking(booking_id: BookingId, service: Service) -> BookingRead:
    return BookingRead.model_validate(service.get(booking_id))


@router.patch(
    "/{booking_id}",
    response_model=BookingRead,
    responses={**NOT_FOUND, **CONFLICT, **RULE},
    summary="Modify a booking",
)
def update_booking(booking_id: BookingId, data: BookingUpdate, service: Service) -> BookingRead:
    return BookingRead.model_validate(service.update(booking_id, data))


@router.post(
    "/{booking_id}/cancel",
    response_model=BookingRead,
    responses={**NOT_FOUND, **RULE},
    summary="Cancel a booking",
)
def cancel_booking(booking_id: BookingId, data: BookingCancel, service: Service) -> BookingRead:
    return BookingRead.model_validate(service.cancel(booking_id, data))


@router.post(
    "/{booking_id}/confirm",
    response_model=BookingRead,
    responses={**NOT_FOUND, **RULE, 403: {"model": ErrorResponse, "description": "Admin only"}},
    summary="Confirm a pending booking (admin)",
)
def confirm_booking(booking_id: BookingId, service: Service, _: AdminUser) -> BookingRead:
    return BookingRead.model_validate(service.confirm(booking_id))


@router.get(
    "/{booking_id}/history",
    response_model=list[BookingHistoryRead],
    responses=NOT_FOUND,
    summary="Audit trail of a booking",
)
def booking_history(booking_id: BookingId, service: Service) -> list[BookingHistoryRead]:
    return service.history(booking_id)

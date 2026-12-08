from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import AdminUser, DbSession, PaginationDep, require_admin
from app.schemas import (
    ErrorResponse,
    Page,
    PasswordReset,
    UserCreate,
    UserFilters,
    UserRead,
    UserUpdate,
)
from app.services.user_service import UserService

router = APIRouter(dependencies=[Depends(require_admin)])

UserId = Annotated[int, Path(ge=1, description="User ID")]

NOT_FOUND = {404: {"model": ErrorResponse, "description": "User not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Email taken / user has bookings"}}
RULE = {422: {"model": ErrorResponse, "description": "Validation or business rule violation"}}


def get_user_service(db: DbSession) -> UserService:
    return UserService(db)


Service = Annotated[UserService, Depends(get_user_service)]


@router.get("", response_model=Page[UserRead], summary="List users")
def list_users(
    service: Service, pagination: PaginationDep, filters: Annotated[UserFilters, Query()]
) -> Page[UserRead]:
    return service.search(filters, pagination)


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT, **RULE},
    summary="Create a user with a role",
)
def create_user(data: UserCreate, service: Service) -> UserRead:
    return UserRead.model_validate(service.create(data))


@router.get("/{user_id}", response_model=UserRead, responses=NOT_FOUND, summary="Get a user")
def get_user(user_id: UserId, service: Service) -> UserRead:
    return UserRead.model_validate(service.get(user_id))


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    responses={**NOT_FOUND, **CONFLICT, **RULE},
    summary="Update a user (name, email, role, active)",
)
def update_user(user_id: UserId, data: UserUpdate, service: Service, admin: AdminUser) -> UserRead:
    return UserRead.model_validate(service.update(user_id, data, actor=admin))


@router.put(
    "/{user_id}/password",
    response_model=UserRead,
    responses={**NOT_FOUND, **RULE},
    summary="Set a new password for a user",
)
def reset_password(user_id: UserId, data: PasswordReset, service: Service) -> UserRead:
    return UserRead.model_validate(service.reset_password(user_id, data))


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT, **RULE},
    summary="Delete a user without bookings",
)
def delete_user(user_id: UserId, service: Service, admin: AdminUser) -> None:
    service.delete(user_id, actor=admin)

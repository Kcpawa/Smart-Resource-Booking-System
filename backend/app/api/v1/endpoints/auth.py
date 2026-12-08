from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, DbSession
from app.schemas import ErrorResponse, LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserRead
from app.services.auth_service import AuthService

router = APIRouter()


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(db)


Service = Annotated[AuthService, Depends(get_auth_service)]


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email already registered"}},
    summary="Create a user account",
)
def register(data: RegisterRequest, service: Service) -> UserRead:
    return UserRead.model_validate(service.register(data))


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid email or password"},
        403: {"model": ErrorResponse, "description": "Account disabled"},
    },
    summary="Log in and get an access token",
)
def login(data: LoginRequest, service: Service) -> TokenResponse:
    return service.login(data)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Refresh token invalid, revoked or expired"},
        403: {"model": ErrorResponse, "description": "Account disabled"},
    },
    summary="Exchange a refresh token for a new token pair",
)
def refresh(data: RefreshRequest, service: Service) -> TokenResponse:
    return service.refresh(data)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Revoke a refresh token")
def logout(data: RefreshRequest, service: Service) -> None:
    service.logout(data)


@router.get("/me", response_model=UserRead, summary="Get the logged-in user")
def me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)

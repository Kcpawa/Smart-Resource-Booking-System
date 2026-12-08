import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppException(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "BAD_REQUEST"

    def __init__(self, message: str, *, code: str | None = None, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        self.details = details


class NotFoundError(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NOT_FOUND"


class UnauthorizedError(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "UNAUTHORIZED"


class ForbiddenError(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    code = "FORBIDDEN"


class ConflictError(AppException):
    status_code = status.HTTP_409_CONFLICT
    code = "CONFLICT"


class BusinessRuleError(AppException):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "BUSINESS_RULE_VIOLATION"


CONSTRAINT_ERRORS: dict[str, tuple[int, str, str]] = {
    "ex_bookings_no_overlap": (
        status.HTTP_409_CONFLICT,
        "BOOKING_OVERLAP",
        "The resource is already booked for an overlapping time slot.",
    ),
    "ck_bookings_end_after_start": (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "INVALID_TIME_RANGE",
        "End time must be after start time.",
    ),
    "uq_resources_name_lower": (
        status.HTTP_409_CONFLICT,
        "RESOURCE_NAME_TAKEN",
        "A resource with this name already exists.",
    ),
    "uq_users_email_lower": (
        status.HTTP_409_CONFLICT,
        "EMAIL_TAKEN",
        "A user with this email already exists.",
    ),
    "uq_resource_types_name_lower": (
        status.HTTP_409_CONFLICT,
        "RESOURCE_TYPE_NAME_TAKEN",
        "A resource type with this name already exists.",
    ),
    "fk_resources_type_id_resource_types": (
        status.HTTP_409_CONFLICT,
        "RESOURCE_TYPE_IN_USE",
        "This resource type is used by resources or no longer exists.",
    ),
    "uq_roles_name": (
        status.HTTP_409_CONFLICT,
        "ROLE_NAME_TAKEN",
        "A role with this name already exists.",
    ),
    "fk_users_role_id_roles": (
        status.HTTP_409_CONFLICT,
        "ROLE_IN_USE",
        "This role is assigned to users and cannot be removed.",
    ),
    "ck_resources_capacity_positive": (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "INVALID_CAPACITY",
        "Capacity must be greater than zero.",
    ),
}


def _error(status_code: int, code: str, message: str, details: Any = None) -> JSONResponse:
    body: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        body["details"] = details
    return JSONResponse(status_code=status_code, content=jsonable_encoder({"error": body}))


async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
    response = _error(exc.status_code, exc.code, exc.message, exc.details)
    if isinstance(exc, UnauthorizedError):
        response.headers["WWW-Authenticate"] = "Bearer"
    return response


async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }.get(exc.status_code, "HTTP_ERROR")
    return _error(exc.status_code, code, str(exc.detail))


async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in err["loc"] if part != "body"),
            "message": err["msg"],
            "type": err["type"],
        }
        for err in exc.errors()
    ]
    return _error(
        status.HTTP_422_UNPROCESSABLE_CONTENT, "VALIDATION_ERROR", "Request validation failed.", details
    )


async def integrity_error_handler(_: Request, exc: IntegrityError) -> JSONResponse:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint in CONSTRAINT_ERRORS:
        status_code, code, message = CONSTRAINT_ERRORS[constraint]
        return _error(status_code, code, message)
    logger.warning("Unmapped integrity error (constraint=%s): %s", constraint, exc.orig)
    return _error(status.HTTP_409_CONFLICT, "DATA_CONFLICT", "The request conflicts with existing data.")


async def stale_data_handler(_: Request, __: StaleDataError) -> JSONResponse:
    return _error(
        status.HTTP_409_CONFLICT,
        "CONCURRENT_MODIFICATION",
        "This record was modified by someone else. Please reload and try again.",
    )


async def database_unavailable_handler(_: Request, exc: OperationalError) -> JSONResponse:
    logger.error("Database error: %s", exc.orig)
    return _error(
        status.HTTP_503_SERVICE_UNAVAILABLE, "DATABASE_UNAVAILABLE", "The database is unavailable."
    )


async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error", exc_info=exc)
    return _error(
        status.HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "An unexpected error occurred."
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(StaleDataError, stale_data_handler)
    app.add_exception_handler(OperationalError, database_unavailable_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

import math
import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.security import BCRYPT_MAX_BYTES
from app.models import BookingAction, BookingStatus, ResourceStatus
from app.utils.datetime_utils import to_utc


T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


@dataclass(frozen=True)
class Pagination:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def build(cls, items: list[Any], total: int, page: int, page_size: int) -> "Page[T]":
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=math.ceil(total / page_size) if total else 0,
        )


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


PASSWORD_MIN_LENGTH = 8


def _password_strength(value: str) -> str:
    if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(f"Password must be at most {BCRYPT_MAX_BYTES} bytes long")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Password must contain at least one letter and one number")
    return value
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, Field(min_length=PASSWORD_MIN_LENGTH), AfterValidator(_password_strength)]
RoleId = Annotated[int, Field(ge=1)]


class UserRead(ORMModel):
    id: int
    full_name: str
    email: str
    role_id: int
    role: str = Field(validation_alias="role_name")
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: FullName
    email: NormalizedEmail
    password: Password
    role_id: RoleId
    is_active: bool = True


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: FullName | None = None
    email: NormalizedEmail | None = None
    role_id: RoleId | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_null(self) -> "UserUpdate":
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"'{field}' cannot be null")
        return self


class PasswordReset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: Password


class UserSortField(str, Enum):
    FULL_NAME = "full_name"
    EMAIL = "email"
    CREATED_AT = "created_at"


class UserFilters(BaseModel):
    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = Field(
        None, description="Matches name or email (case-insensitive)."
    )
    role_id: RoleId | None = None
    is_active: bool | None = None
    sort_by: UserSortField = UserSortField.FULL_NAME
    sort_order: SortOrder = SortOrder.ASC


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: FullName
    email: NormalizedEmail
    password: Password


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_expires_in: int
    user: UserRead


ROLE_NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]{1,49}$")


def _normalize_role_name(value: str) -> str:
    normalized = re.sub(r"[\s\-]+", "_", value.strip()).upper()
    if not ROLE_NAME_PATTERN.fullmatch(normalized):
        raise ValueError(
            "Role name must be 2-50 characters: letters, numbers and underscores, starting with a letter"
        )
    return normalized
RoleName = Annotated[str, AfterValidator(_normalize_role_name)]


class RoleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RoleName


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RoleName


class RoleRead(BaseModel):
    id: int
    name: str
    is_system: bool
    user_count: int
    created_at: datetime


TypeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
IconName = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z]{1,30}$")]


class ResourceTypeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: TypeName
    icon: IconName = "shapes"


class ResourceTypeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: TypeName | None = None
    icon: IconName | None = None


class ResourceTypeInfo(ORMModel):
    id: int
    name: str
    icon: str


class ResourceTypeRead(BaseModel):
    id: int
    name: str
    icon: str
    resource_count: int
    created_at: datetime


NameStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
LocationStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
DescriptionStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Capacity = Annotated[int, Field(ge=1, le=10_000)]
TypeId = Annotated[int, Field(ge=1, description="ID from /resource-types")]


class ResourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NameStr
    type_id: TypeId
    location: LocationStr
    capacity: Capacity
    description: DescriptionStr | None = None
    status: ResourceStatus = ResourceStatus.ACTIVE

    @field_validator("description")
    @classmethod
    def blank_description_to_none(cls, value: str | None) -> str | None:
        return value or None


class ResourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NameStr | None = None
    type_id: TypeId | None = None
    location: LocationStr | None = None
    capacity: Capacity | None = None
    description: DescriptionStr | None = None

    @field_validator("description")
    @classmethod
    def blank_description_to_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self) -> "ResourceUpdate":
        for field in ("name", "type_id", "location", "capacity"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"'{field}' cannot be null")
        return self


class ResourceStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ResourceStatus


class ResourceRead(ORMModel):
    id: int
    name: str
    type: ResourceTypeInfo
    location: str
    capacity: int
    description: str | None
    status: ResourceStatus
    created_at: datetime
    updated_at: datetime


class ResourceSortField(str, Enum):
    NAME = "name"
    TYPE = "type"
    LOCATION = "location"
    CAPACITY = "capacity"
    STATUS = "status"
    CREATED_AT = "created_at"


class ResourceFilters(BaseModel):
    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = Field(
        None, description="Matches name, location or description (case-insensitive)."
    )
    type_id: Annotated[int, Field(ge=1)] | None = None
    status: ResourceStatus | None = None
    min_capacity: Annotated[int, Field(ge=1)] | None = None
    sort_by: ResourceSortField = ResourceSortField.NAME
    sort_order: SortOrder = SortOrder.ASC


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
When = AwareDatetime


def _check_order(start: datetime | None, end: datetime | None) -> None:
    if start is not None and end is not None and end <= start:
        raise ValueError("end_time must be after start_time")


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_id: int = Field(ge=1)
    title: Title
    notes: Notes | None = None
    start_time: When
    end_time: When

    @model_validator(mode="after")
    def normalize(self) -> "BookingCreate":
        _check_order(self.start_time, self.end_time)
        self.start_time, self.end_time = to_utc(self.start_time), to_utc(self.end_time)
        self.notes = self.notes or None
        return self


class BookingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1, description="The booking version you edited (from BookingRead.version)")
    resource_id: int | None = Field(None, ge=1)
    title: Title | None = None
    notes: Notes | None = None
    start_time: When | None = None
    end_time: When | None = None

    @model_validator(mode="after")
    def normalize(self) -> "BookingUpdate":
        for field in ("resource_id", "title", "start_time", "end_time"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"'{field}' cannot be null")
        _check_order(self.start_time, self.end_time)
        if self.start_time:
            self.start_time = to_utc(self.start_time)
        if self.end_time:
            self.end_time = to_utc(self.end_time)
        if "notes" in self.model_fields_set:
            self.notes = self.notes or None
        return self


class BookingCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class BookingScope(str, Enum):
    UPCOMING = "upcoming"
    PAST = "past"
    ALL = "all"


class BookingSortField(str, Enum):
    START_TIME = "start_time"
    CREATED_AT = "created_at"


class BookingFilters(BaseModel):
    scope: BookingScope = BookingScope.ALL
    status: BookingStatus | None = None
    resource_id: int | None = Field(None, ge=1)
    user_id: int | None = Field(None, ge=1, description="Admins only; ignored for regular users")
    start_from: AwareDatetime | None = Field(None, description="Bookings starting at/after this instant")
    start_to: AwareDatetime | None = Field(None, description="Bookings starting before this instant")
    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = Field(
        None, description="Matches title, resource name, or (admins) user name/email"
    )
    sort_by: BookingSortField = BookingSortField.START_TIME
    sort_order: SortOrder = SortOrder.ASC


class AvailabilityQuery(BaseModel):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def check(self) -> "AvailabilityQuery":
        _check_order(self.start, self.end)
        self.start, self.end = to_utc(self.start), to_utc(self.end)
        return self


class BookingResourceInfo(ORMModel):
    id: int
    name: str
    type: ResourceTypeInfo
    location: str
    status: ResourceStatus


class BookingUserInfo(ORMModel):
    id: int
    full_name: str
    email: str


class BookingRead(ORMModel):
    id: int
    resource: BookingResourceInfo
    user: BookingUserInfo
    title: str
    notes: str | None
    start_time: datetime
    end_time: datetime
    status: BookingStatus
    cancelled_at: datetime | None
    cancellation_reason: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class BusySlot(BaseModel):
    start_time: datetime
    end_time: datetime
    status: BookingStatus
    is_mine: bool
    booking_id: int | None = None
    title: str | None = None
    booked_by: str | None = None


class AvailabilityRead(BaseModel):
    resource_id: int
    resource_status: ResourceStatus
    start: datetime
    end: datetime
    slot_minutes: int
    busy: list[BusySlot]


class HistoryActor(ORMModel):
    id: int
    full_name: str


class BookingHistoryRead(ORMModel):
    id: int
    action: BookingAction
    from_status: BookingStatus | None
    to_status: BookingStatus | None
    changes: dict[str, Any] | None
    note: str | None
    changed_by: HistoryActor | None
    created_at: datetime


class ResourceStats(BaseModel):
    total: int
    active: int
    inactive: int
    maintenance: int
    booked_now: int
    available_now: int


class BookingStats(BaseModel):
    upcoming: int
    pending: int
    today: int
    total: int


class DashboardSummary(BaseModel):
    scope: str
    resources: ResourceStats
    bookings: BookingStats
    upcoming_bookings: list[BookingRead]

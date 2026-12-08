from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Booking, BookingAction, BookingHistory, BookingStatus, Resource, ResourceStatus, User
from app.repositories.booking_repository import BookingRepository
from app.schemas import (
    AvailabilityQuery,
    AvailabilityRead,
    BookingCancel,
    BookingCreate,
    BookingFilters,
    BookingHistoryRead,
    BookingRead,
    BookingUpdate,
    BusySlot,
    Page,
    Pagination,
)
from app.utils.datetime_utils import is_aligned, utc_now

EDITABLE_FIELDS = ("resource_id", "title", "notes", "start_time", "end_time")
SCHEDULE_FIELDS = {"resource_id", "start_time", "end_time"}


class BookingService:
    def __init__(self, db: Session, actor: User) -> None:
        self.db = db
        self.actor = actor
        self.repo = BookingRepository(db)

    def get(self, booking_id: int, *, for_update: bool = False) -> Booking:
        booking = self.repo.get(booking_id, for_update=for_update)
        if booking is None or not self._can_access(booking):
            raise NotFoundError(f"Booking with id {booking_id} was not found.", code="BOOKING_NOT_FOUND")
        return booking

    def search(self, filters: BookingFilters, pagination: Pagination) -> Page[BookingRead]:
        items, total = self.repo.search(
            filters,
            owner_id=None if self.actor.is_admin else self.actor.id,
            include_user_search=self.actor.is_admin,
            now=utc_now(),
            offset=pagination.offset,
            limit=pagination.page_size,
        )
        return Page[BookingRead].build(
            items=[BookingRead.model_validate(b) for b in items],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    def history(self, booking_id: int) -> list[BookingHistoryRead]:
        self.get(booking_id)
        return [BookingHistoryRead.model_validate(h) for h in self.repo.history(booking_id)]

    def availability(self, resource: Resource, query: AvailabilityQuery) -> AvailabilityRead:
        if query.end - query.start > timedelta(days=settings.AVAILABILITY_MAX_RANGE_DAYS):
            raise BusinessRuleError(
                f"The range can be at most {settings.AVAILABILITY_MAX_RANGE_DAYS} days.",
                code="RANGE_TOO_LARGE",
            )
        busy = []
        for b in self.repo.busy_between(resource.id, query.start, query.end):
            visible = self._can_access(b)
            busy.append(
                BusySlot(
                    start_time=b.start_time,
                    end_time=b.end_time,
                    status=b.status,
                    is_mine=b.user_id == self.actor.id,
                    booking_id=b.id if visible else None,
                    title=b.title if visible else None,
                    booked_by=b.user.full_name if visible else None,
                )
            )
        return AvailabilityRead(
            resource_id=resource.id,
            resource_status=resource.status,
            start=query.start,
            end=query.end,
            slot_minutes=settings.BOOKING_SLOT_MINUTES,
            busy=busy,
        )

    def create(self, data: BookingCreate) -> Booking:
        resource = self._bookable_resource(data.resource_id)
        self._validate_times(data.start_time, data.end_time)
        self._ensure_no_conflict(resource.id, data.start_time, data.end_time)

        status = BookingStatus.CONFIRMED if self.actor.is_admin else BookingStatus.PENDING
        booking = self.repo.add(
            Booking(
                resource_id=resource.id,
                user_id=self.actor.id,
                title=data.title,
                notes=data.notes,
                start_time=data.start_time,
                end_time=data.end_time,
                status=status,
            )
        )
        self._record(booking, BookingAction.CREATED, from_status=None, to_status=status)
        return self._commit(booking)

    def update(self, booking_id: int, data: BookingUpdate) -> Booking:
        booking = self.get(booking_id, for_update=True)
        if data.version != booking.version:
            raise ConflictError(
                "This booking was changed by someone else. Reload it and try again.",
                code="CONCURRENT_MODIFICATION",
                details={"current_version": booking.version},
            )
        self._ensure_modifiable(booking)

        requested = data.model_dump(exclude_unset=True, include=set(EDITABLE_FIELDS))
        changes = {
            field: {"old": getattr(booking, field), "new": value}
            for field, value in requested.items()
            if getattr(booking, field) != value
        }
        if not changes:
            return booking

        if SCHEDULE_FIELDS & changes.keys():
            resource_id = requested.get("resource_id", booking.resource_id)
            start = requested.get("start_time", booking.start_time)
            end = requested.get("end_time", booking.end_time)
            if end <= start:
                raise BusinessRuleError("End time must be after start time.", code="INVALID_TIME_RANGE")
            self._bookable_resource(resource_id)
            self._validate_times(start, end)
            self._ensure_no_conflict(resource_id, start, end, exclude_id=booking.id)

        old_status = booking.status
        for field, change in changes.items():
            setattr(booking, field, change["new"])
        if "resource_id" in changes:
            booking.resource = self.db.get(Resource, booking.resource_id)

        if SCHEDULE_FIELDS & changes.keys() and not self.actor.is_admin:
            booking.status = BookingStatus.PENDING

        self._record(
            booking, BookingAction.UPDATED, from_status=old_status, to_status=booking.status, changes=changes
        )
        return self._commit(booking)

    def confirm(self, booking_id: int) -> Booking:
        booking = self.get(booking_id, for_update=True)
        if booking.status != BookingStatus.PENDING:
            raise BusinessRuleError(
                f"Only pending bookings can be confirmed (this one is {booking.status.value}).",
                code="INVALID_STATUS_TRANSITION",
            )
        if booking.end_time <= utc_now():
            raise BusinessRuleError("This booking has already ended.", code="BOOKING_IN_PAST")
        booking.status = BookingStatus.CONFIRMED
        self._record(booking, BookingAction.STATUS_CHANGED, BookingStatus.PENDING, BookingStatus.CONFIRMED)
        return self._commit(booking)

    def cancel(self, booking_id: int, data: BookingCancel) -> Booking:
        booking = self.get(booking_id, for_update=True)
        if booking.status == BookingStatus.CANCELLED:
            raise BusinessRuleError("This booking is already cancelled.", code="ALREADY_CANCELLED")
        if booking.end_time <= utc_now():
            raise BusinessRuleError("Past bookings cannot be cancelled.", code="BOOKING_IN_PAST")
        old_status = booking.status
        booking.status = BookingStatus.CANCELLED
        booking.cancelled_at = utc_now()
        booking.cancellation_reason = data.reason
        self._record(booking, BookingAction.CANCELLED, old_status, BookingStatus.CANCELLED, note=data.reason)
        return self._commit(booking)

    def _can_access(self, booking: Booking) -> bool:
        return self.actor.is_admin or booking.user_id == self.actor.id

    def _bookable_resource(self, resource_id: int) -> Resource:
        resource = self.repo.lock_resource(resource_id)
        if resource is None:
            raise NotFoundError(f"Resource with id {resource_id} was not found.", code="RESOURCE_NOT_FOUND")
        if resource.status != ResourceStatus.ACTIVE:
            reason = "under maintenance" if resource.status == ResourceStatus.MAINTENANCE else "disabled"
            raise BusinessRuleError(
                f"'{resource.name}' is {reason} and cannot be booked.", code="RESOURCE_UNAVAILABLE"
            )
        return resource

    @staticmethod
    def _validate_times(start: datetime, end: datetime) -> None:
        now = utc_now()
        slot = settings.BOOKING_SLOT_MINUTES
        if start < now:
            raise BusinessRuleError("Bookings cannot start in the past.", code="BOOKING_IN_PAST")
        if not (is_aligned(start, slot) and is_aligned(end, slot)):
            raise BusinessRuleError(
                f"Start and end times must be on a {slot}-minute boundary (e.g. 10:00, 10:{slot:02d}).",
                code="SLOT_MISALIGNED",
            )
        duration = end - start
        min_duration = timedelta(minutes=settings.BOOKING_MIN_DURATION_MINUTES)
        max_duration = timedelta(hours=settings.BOOKING_MAX_DURATION_HOURS)
        if not min_duration <= duration <= max_duration:
            raise BusinessRuleError(
                f"A booking must last between {settings.BOOKING_MIN_DURATION_MINUTES} minutes "
                f"and {settings.BOOKING_MAX_DURATION_HOURS} hours.",
                code="INVALID_DURATION",
            )
        if start > now + timedelta(days=settings.BOOKING_MAX_ADVANCE_DAYS):
            raise BusinessRuleError(
                f"Bookings can be made at most {settings.BOOKING_MAX_ADVANCE_DAYS} days in advance.",
                code="BOOKING_TOO_FAR_AHEAD",
            )

    def _ensure_no_conflict(
        self, resource_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> None:
        conflicts = self.repo.find_conflicts(resource_id, start, end, exclude_id=exclude_id)
        if conflicts:
            raise ConflictError(
                "The resource is already booked for an overlapping time slot.",
                code="BOOKING_OVERLAP",
                details={
                    "conflicts": [
                        {"start_time": c.start_time.isoformat(), "end_time": c.end_time.isoformat()}
                        for c in conflicts
                    ]
                },
            )

    @staticmethod
    def _ensure_modifiable(booking: Booking) -> None:
        if booking.status == BookingStatus.CANCELLED:
            raise BusinessRuleError("Cancelled bookings cannot be modified.", code="BOOKING_NOT_MODIFIABLE")
        if booking.start_time <= utc_now():
            raise BusinessRuleError(
                "Bookings that have already started cannot be modified.", code="BOOKING_NOT_MODIFIABLE"
            )

    def _record(
        self,
        booking: Booking,
        action: BookingAction,
        from_status: BookingStatus | None,
        to_status: BookingStatus | None,
        changes: dict[str, dict[str, Any]] | None = None,
        note: str | None = None,
    ) -> None:
        self.repo.add_history(
            BookingHistory(
                booking=booking,
                action=action,
                from_status=from_status,
                to_status=to_status,
                changed_by_id=self.actor.id,
                changes=_jsonable(changes) if changes else None,
                note=note,
            )
        )

    def _commit(self, booking: Booking) -> Booking:
        self.db.commit()
        self.db.refresh(booking)
        return booking


def _jsonable(changes: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        field: {k: v.isoformat() if isinstance(v, datetime) else v for k, v in diff.items()}
        for field, diff in changes.items()
    }

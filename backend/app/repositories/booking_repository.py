from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Booking, BookingHistory, BookingStatus, Resource, ResourceStatus, User
from app.schemas import BookingFilters, BookingScope, SortOrder
from app.utils.query_utils import LIKE_ESCAPE_CHAR, contains_pattern

NOT_CANCELLED = Booking.status != BookingStatus.CANCELLED


def _with_details(stmt: Select) -> Select:
    return stmt.options(joinedload(Booking.resource), joinedload(Booking.user))


def overlaps(start: datetime, end: datetime) -> ColumnElement[bool]:
    return (Booking.start_time < end) & (Booking.end_time > start)


class BookingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, booking_id: int, *, for_update: bool = False) -> Booking | None:
        stmt = _with_details(select(Booking).where(Booking.id == booking_id))
        if for_update:
            stmt = stmt.with_for_update(of=Booking)
        return self.db.scalars(stmt).unique().one_or_none()

    def lock_resource(self, resource_id: int) -> Resource | None:
        stmt = select(Resource).where(Resource.id == resource_id).with_for_update(read=True, of=Resource)
        return self.db.scalars(stmt).one_or_none()

    def find_conflicts(
        self, resource_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> Sequence[Booking]:
        stmt = select(Booking).where(
            Booking.resource_id == resource_id, NOT_CANCELLED, overlaps(start, end)
        )
        if exclude_id is not None:
            stmt = stmt.where(Booking.id != exclude_id)
        return self.db.scalars(stmt.order_by(Booking.start_time)).all()

    def busy_between(self, resource_id: int, start: datetime, end: datetime) -> Sequence[Booking]:
        stmt = _with_details(
            select(Booking)
            .where(Booking.resource_id == resource_id, NOT_CANCELLED, overlaps(start, end))
            .order_by(Booking.start_time)
        )
        return self.db.scalars(stmt).unique().all()

    def search(
        self,
        filters: BookingFilters,
        *,
        owner_id: int | None,
        include_user_search: bool,
        now: datetime,
        offset: int,
        limit: int,
    ) -> tuple[Sequence[Booking], int]:
        conditions = self._conditions(filters, owner_id, include_user_search, now)

        count_stmt = select(func.count(Booking.id)).select_from(Booking).join(Booking.resource)
        if include_user_search:
            count_stmt = count_stmt.join(Booking.user)
        total = self.db.scalar(count_stmt.where(*conditions)) or 0

        sort_column = getattr(Booking, filters.sort_by.value)
        order = sort_column.desc() if filters.sort_order == SortOrder.DESC else sort_column.asc()
        stmt = (
            select(Booking)
            .join(Booking.resource)
            .join(Booking.user)
            .where(*conditions)
            .options(joinedload(Booking.resource), joinedload(Booking.user))
            .order_by(order, Booking.id)
            .offset(offset)
            .limit(limit)
        )
        return self.db.scalars(stmt).unique().all(), total

    def history(self, booking_id: int) -> Sequence[BookingHistory]:
        stmt = (
            select(BookingHistory)
            .where(BookingHistory.booking_id == booking_id)
            .options(selectinload(BookingHistory.changed_by))
            .order_by(BookingHistory.created_at, BookingHistory.id)
        )
        return self.db.scalars(stmt).all()

    def resource_status_counts(self) -> dict[ResourceStatus, int]:
        rows = self.db.execute(select(Resource.status, func.count()).group_by(Resource.status)).all()
        return {status: count for status, count in rows}

    def active_resources_in_use(self, now: datetime) -> int:
        stmt = (
            select(func.count(func.distinct(Booking.resource_id)))
            .join(Booking.resource)
            .where(
                NOT_CANCELLED,
                Booking.start_time <= now,
                Booking.end_time > now,
                Resource.status == ResourceStatus.ACTIVE,
            )
        )
        return self.db.scalar(stmt) or 0

    def count(self, *conditions: ColumnElement[bool]) -> int:
        return self.db.scalar(select(func.count(Booking.id)).where(*conditions)) or 0

    def upcoming(self, now: datetime, owner_id: int | None, limit: int) -> Sequence[Booking]:
        stmt = _with_details(
            select(Booking).where(NOT_CANCELLED, Booking.end_time > now).order_by(Booking.start_time)
        )
        if owner_id is not None:
            stmt = stmt.where(Booking.user_id == owner_id)
        return self.db.scalars(stmt.limit(limit)).unique().all()

    def add(self, booking: Booking) -> Booking:
        self.db.add(booking)
        self.db.flush()
        return booking

    def add_history(self, entry: BookingHistory) -> None:
        self.db.add(entry)

    @staticmethod
    def _conditions(
        filters: BookingFilters, owner_id: int | None, include_user_search: bool, now: datetime
    ) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
        if owner_id is not None:
            conditions.append(Booking.user_id == owner_id)
        elif filters.user_id is not None:
            conditions.append(Booking.user_id == filters.user_id)

        if filters.scope == BookingScope.UPCOMING:
            conditions.append(Booking.end_time > now)
        elif filters.scope == BookingScope.PAST:
            conditions.append(Booking.end_time <= now)

        if filters.status is not None:
            conditions.append(Booking.status == filters.status)
        if filters.resource_id is not None:
            conditions.append(Booking.resource_id == filters.resource_id)
        if filters.start_from is not None:
            conditions.append(Booking.start_time >= filters.start_from)
        if filters.start_to is not None:
            conditions.append(Booking.start_time < filters.start_to)

        if filters.search:
            pattern = contains_pattern(filters.search)
            fields = [Booking.title, Resource.name]
            if include_user_search:
                fields += [User.full_name, User.email]
            conditions.append(or_(*(f.ilike(pattern, escape=LIKE_ESCAPE_CHAR) for f in fields)))
        return conditions

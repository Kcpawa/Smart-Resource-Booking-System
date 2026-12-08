from datetime import timedelta

from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, ResourceStatus, User
from app.repositories.booking_repository import NOT_CANCELLED, BookingRepository
from app.schemas import BookingRead, BookingStats, DashboardSummary, ResourceStats
from app.utils.datetime_utils import utc_now

UPCOMING_LIMIT = 5


class DashboardService:
    def __init__(self, db: Session, actor: User) -> None:
        self.actor = actor
        self.repo = BookingRepository(db)

    def summary(self) -> DashboardSummary:
        now = utc_now()
        owner_id = None if self.actor.is_admin else self.actor.id

        by_status = self.repo.resource_status_counts()
        active = by_status.get(ResourceStatus.ACTIVE, 0)
        booked_now = self.repo.active_resources_in_use(now)

        scope = [Booking.user_id == owner_id] if owner_id is not None else []
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        return DashboardSummary(
            scope="mine" if owner_id is not None else "all",
            resources=ResourceStats(
                total=sum(by_status.values()),
                active=active,
                inactive=by_status.get(ResourceStatus.INACTIVE, 0),
                maintenance=by_status.get(ResourceStatus.MAINTENANCE, 0),
                booked_now=booked_now,
                available_now=max(active - booked_now, 0),
            ),
            bookings=BookingStats(
                upcoming=self.repo.count(*scope, NOT_CANCELLED, Booking.end_time > now),
                pending=self.repo.count(
                    *scope, Booking.status == BookingStatus.PENDING, Booking.end_time > now
                ),
                today=self.repo.count(
                    *scope,
                    NOT_CANCELLED,
                    Booking.start_time < day_start + timedelta(days=1),
                    Booking.end_time > day_start,
                ),
                total=self.repo.count(*scope),
            ),
            upcoming_bookings=[
                BookingRead.model_validate(b) for b in self.repo.upcoming(now, owner_id, UPCOMING_LIMIT)
            ],
        )

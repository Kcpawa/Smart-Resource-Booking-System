from collections.abc import Sequence

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import Booking, Role, User, UserRole
from app.schemas import SortOrder, UserFilters
from app.utils.query_utils import LIKE_ESCAPE_CHAR, contains_pattern


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(func.lower(User.email) == email.lower()))

    def email_exists(self, email: str, exclude_id: int | None = None) -> bool:
        conditions = [func.lower(User.email) == email.lower()]
        if exclude_id is not None:
            conditions.append(User.id != exclude_id)
        return bool(self.db.scalar(select(exists().where(*conditions))))

    def has_bookings(self, user_id: int) -> bool:
        return bool(self.db.scalar(select(exists().where(Booking.user_id == user_id))))

    def lock_other_active_admin_ids(self, exclude_id: int) -> list[int]:
        stmt = (
            select(User.id)
            .join(Role, Role.id == User.role_id)
            .where(Role.name == UserRole.ADMIN.value, User.is_active.is_(True), User.id != exclude_id)
            .with_for_update(of=User)
        )
        return list(self.db.scalars(stmt).all())

    def search(self, filters: UserFilters, offset: int, limit: int) -> tuple[Sequence[User], int]:
        conditions = self._conditions(filters)
        total = self.db.scalar(select(func.count(User.id)).where(*conditions)) or 0

        sort_column = getattr(User, filters.sort_by.value)
        order = sort_column.desc() if filters.sort_order == SortOrder.DESC else sort_column.asc()
        stmt = select(User).where(*conditions).order_by(order, User.id).offset(offset).limit(limit)
        return self.db.scalars(stmt).unique().all(), total

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.flush()

    @staticmethod
    def _conditions(filters: UserFilters) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
        if filters.search:
            pattern = contains_pattern(filters.search)
            conditions.append(
                or_(
                    User.full_name.ilike(pattern, escape=LIKE_ESCAPE_CHAR),
                    User.email.ilike(pattern, escape=LIKE_ESCAPE_CHAR),
                )
            )
        if filters.role_id is not None:
            conditions.append(User.role_id == filters.role_id)
        if filters.is_active is not None:
            conditions.append(User.is_active.is_(filters.is_active))
        return conditions

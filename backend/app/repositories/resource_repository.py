from collections.abc import Sequence

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import Booking, Resource, ResourceType
from app.schemas import ResourceFilters, ResourceSortField, SortOrder
from app.utils.query_utils import LIKE_ESCAPE_CHAR, contains_pattern


class ResourceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, resource_id: int) -> Resource | None:
        return self.db.get(Resource, resource_id)

    def name_exists(self, name: str, exclude_id: int | None = None) -> bool:
        conditions = [func.lower(Resource.name) == name.lower()]
        if exclude_id is not None:
            conditions.append(Resource.id != exclude_id)
        return bool(self.db.scalar(select(exists().where(*conditions))))

    def has_bookings(self, resource_id: int) -> bool:
        return bool(self.db.scalar(select(exists().where(Booking.resource_id == resource_id))))

    def search(
        self, filters: ResourceFilters, offset: int, limit: int
    ) -> tuple[Sequence[Resource], int]:
        conditions = self._conditions(filters)

        total = self.db.scalar(select(func.count(Resource.id)).where(*conditions)) or 0

        if filters.sort_by == ResourceSortField.TYPE:
            sort_column = func.lower(ResourceType.name)
        else:
            sort_column = getattr(Resource, filters.sort_by.value)
        order = sort_column.desc() if filters.sort_order == SortOrder.DESC else sort_column.asc()
        stmt = (
            select(Resource)
            .join(ResourceType, ResourceType.id == Resource.type_id)
            .where(*conditions)
            .order_by(order, Resource.id)
            .offset(offset)
            .limit(limit)
        )
        return self.db.scalars(stmt).all(), total

    def add(self, resource: Resource) -> Resource:
        self.db.add(resource)
        self.db.flush()
        return resource

    def delete(self, resource: Resource) -> None:
        self.db.delete(resource)
        self.db.flush()

    @staticmethod
    def _conditions(filters: ResourceFilters) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
        if filters.search:
            pattern = contains_pattern(filters.search)
            conditions.append(
                or_(
                    Resource.name.ilike(pattern, escape=LIKE_ESCAPE_CHAR),
                    Resource.location.ilike(pattern, escape=LIKE_ESCAPE_CHAR),
                    Resource.description.ilike(pattern, escape=LIKE_ESCAPE_CHAR),
                )
            )
        if filters.type_id is not None:
            conditions.append(Resource.type_id == filters.type_id)
        if filters.status is not None:
            conditions.append(Resource.status == filters.status)
        if filters.min_capacity is not None:
            conditions.append(Resource.capacity >= filters.min_capacity)
        return conditions

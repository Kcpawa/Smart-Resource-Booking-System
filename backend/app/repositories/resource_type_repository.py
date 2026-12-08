from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models import Resource, ResourceType


class ResourceTypeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, type_id: int) -> ResourceType | None:
        return self.db.get(ResourceType, type_id)

    def name_exists(self, name: str, exclude_id: int | None = None) -> bool:
        conditions = [func.lower(ResourceType.name) == name.lower()]
        if exclude_id is not None:
            conditions.append(ResourceType.id != exclude_id)
        return bool(self.db.scalar(select(exists().where(*conditions))))

    def list_with_resource_counts(self) -> list[tuple[ResourceType, int]]:
        stmt = (
            select(ResourceType, func.count(Resource.id))
            .outerjoin(Resource, Resource.type_id == ResourceType.id)
            .group_by(ResourceType.id)
            .order_by(func.lower(ResourceType.name))
        )
        return [(t, count) for t, count in self.db.execute(stmt).all()]

    def resource_count(self, type_id: int) -> int:
        return self.db.scalar(select(func.count(Resource.id)).where(Resource.type_id == type_id)) or 0

    def add(self, resource_type: ResourceType) -> ResourceType:
        self.db.add(resource_type)
        self.db.flush()
        return resource_type

    def delete(self, resource_type: ResourceType) -> None:
        self.db.delete(resource_type)
        self.db.flush()

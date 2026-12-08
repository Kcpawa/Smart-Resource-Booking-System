from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import ResourceType
from app.repositories.resource_type_repository import ResourceTypeRepository
from app.schemas import ResourceTypeCreate, ResourceTypeRead, ResourceTypeUpdate


class ResourceTypeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ResourceTypeRepository(db)

    def get(self, type_id: int) -> ResourceType:
        resource_type = self.repo.get(type_id)
        if resource_type is None:
            raise NotFoundError(
                f"Resource type with id {type_id} was not found.", code="RESOURCE_TYPE_NOT_FOUND"
            )
        return resource_type

    def list_all(self) -> list[ResourceTypeRead]:
        return [self._to_read(t, count) for t, count in self.repo.list_with_resource_counts()]

    def read(self, resource_type: ResourceType) -> ResourceTypeRead:
        return self._to_read(resource_type, self.repo.resource_count(resource_type.id))

    def create(self, data: ResourceTypeCreate) -> ResourceType:
        self._ensure_name_available(data.name)
        resource_type = self.repo.add(ResourceType(name=data.name, icon=data.icon))
        return self._commit(resource_type)

    def update(self, type_id: int, data: ResourceTypeUpdate) -> ResourceType:
        resource_type = self.get(type_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        new_name = changes.get("name")
        if new_name is not None and new_name.lower() != resource_type.name.lower():
            self._ensure_name_available(new_name, exclude_id=type_id)
        for field, value in changes.items():
            setattr(resource_type, field, value)
        return self._commit(resource_type)

    def delete(self, type_id: int) -> None:
        resource_type = self.get(type_id)
        count = self.repo.resource_count(type_id)
        if count:
            raise ConflictError(
                f"{count} resource(s) use this type. Change their type before deleting it.",
                code="RESOURCE_TYPE_IN_USE",
                details={"resource_count": count},
            )
        self.repo.delete(resource_type)
        self.db.commit()

    def _ensure_name_available(self, name: str, exclude_id: int | None = None) -> None:
        if self.repo.name_exists(name, exclude_id=exclude_id):
            raise ConflictError(
                f"A resource type named '{name}' already exists.", code="RESOURCE_TYPE_NAME_TAKEN"
            )

    def _commit(self, resource_type: ResourceType) -> ResourceType:
        self.db.commit()
        self.db.refresh(resource_type)
        return resource_type

    @staticmethod
    def _to_read(resource_type: ResourceType, resource_count: int) -> ResourceTypeRead:
        return ResourceTypeRead(
            id=resource_type.id,
            name=resource_type.name,
            icon=resource_type.icon,
            resource_count=resource_count,
            created_at=resource_type.created_at,
        )

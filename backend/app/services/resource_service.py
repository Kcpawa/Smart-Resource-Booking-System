from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Resource, ResourceStatus
from app.repositories.resource_repository import ResourceRepository
from app.repositories.resource_type_repository import ResourceTypeRepository
from app.schemas import (
    Page,
    Pagination,
    ResourceCreate,
    ResourceFilters,
    ResourceRead,
    ResourceUpdate,
)


class ResourceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ResourceRepository(db)
        self.types = ResourceTypeRepository(db)

    def get(self, resource_id: int) -> Resource:
        resource = self.repo.get(resource_id)
        if resource is None:
            raise NotFoundError(
                f"Resource with id {resource_id} was not found.", code="RESOURCE_NOT_FOUND"
            )
        return resource

    def search(self, filters: ResourceFilters, pagination: Pagination) -> Page[ResourceRead]:
        items, total = self.repo.search(filters, pagination.offset, pagination.page_size)
        return Page[ResourceRead].build(
            items=[ResourceRead.model_validate(item) for item in items],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    def create(self, data: ResourceCreate) -> Resource:
        self._ensure_name_available(data.name)
        self._ensure_type_exists(data.type_id)
        resource = self.repo.add(Resource(**data.model_dump()))
        return self._commit(resource)

    def update(self, resource_id: int, data: ResourceUpdate) -> Resource:
        resource = self.get(resource_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return resource

        new_name = changes.get("name")
        if new_name is not None and new_name.lower() != resource.name.lower():
            self._ensure_name_available(new_name, exclude_id=resource_id)
        if "type_id" in changes and changes["type_id"] != resource.type_id:
            self._ensure_type_exists(changes["type_id"])

        for field, value in changes.items():
            setattr(resource, field, value)
        if "type_id" in changes:
            resource.type = self.types.get(resource.type_id)
        return self._commit(resource)

    def set_status(self, resource_id: int, status: ResourceStatus) -> Resource:
        resource = self.get(resource_id)
        if resource.status == status:
            return resource
        resource.status = status
        return self._commit(resource)

    def delete(self, resource_id: int) -> None:
        resource = self.get(resource_id)
        if self.repo.has_bookings(resource_id):
            raise ConflictError(
                "This resource has bookings and cannot be deleted. Disable it instead "
                "to keep its booking history.",
                code="RESOURCE_HAS_BOOKINGS",
            )
        self.repo.delete(resource)
        self.db.commit()

    def _ensure_type_exists(self, type_id: int) -> None:
        if self.types.get(type_id) is None:
            raise BusinessRuleError(
                f"Resource type with id {type_id} does not exist.", code="INVALID_RESOURCE_TYPE"
            )

    def _ensure_name_available(self, name: str, exclude_id: int | None = None) -> None:
        if self.repo.name_exists(name, exclude_id=exclude_id):
            raise ConflictError(
                f"A resource named '{name}' already exists.", code="RESOURCE_NAME_TAKEN"
            )

    def _commit(self, resource: Resource) -> Resource:
        self.db.commit()
        self.db.refresh(resource)
        return resource

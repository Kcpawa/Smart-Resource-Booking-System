from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Role
from app.repositories.role_repository import RoleRepository
from app.schemas import RoleCreate, RoleRead, RoleUpdate


class RoleService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = RoleRepository(db)

    def get(self, role_id: int) -> Role:
        role = self.repo.get(role_id)
        if role is None:
            raise NotFoundError(f"Role with id {role_id} was not found.", code="ROLE_NOT_FOUND")
        return role

    def list_all(self) -> list[RoleRead]:
        return [self._to_read(role, count) for role, count in self.repo.list_with_user_counts()]

    def read(self, role: Role) -> RoleRead:
        return self._to_read(role, self.repo.user_count(role.id))

    def create(self, data: RoleCreate) -> Role:
        self._ensure_name_available(data.name)
        role = self.repo.add(Role(name=data.name))
        self.db.commit()
        self.db.refresh(role)
        return role

    def rename(self, role_id: int, data: RoleUpdate) -> Role:
        role = self.get(role_id)
        if role.name == data.name:
            return role
        self._ensure_not_system(role, "renamed")
        self._ensure_name_available(data.name, exclude_id=role_id)
        role.name = data.name
        self.db.commit()
        self.db.refresh(role)
        return role

    def delete(self, role_id: int) -> None:
        role = self.get(role_id)
        self._ensure_not_system(role, "deleted")
        users = self.repo.user_count(role_id)
        if users:
            raise ConflictError(
                f"This role is assigned to {users} user(s). Reassign them before deleting it.",
                code="ROLE_IN_USE",
                details={"user_count": users},
            )
        self.repo.delete(role)
        self.db.commit()

    @staticmethod
    def _ensure_not_system(role: Role, action: str) -> None:
        if role.is_system:
            raise BusinessRuleError(
                f"'{role.name}' is a built-in role and cannot be {action}.", code="SYSTEM_ROLE"
            )

    def _ensure_name_available(self, name: str, exclude_id: int | None = None) -> None:
        if self.repo.name_exists(name, exclude_id=exclude_id):
            raise ConflictError(f"A role named '{name}' already exists.", code="ROLE_NAME_TAKEN")

    @staticmethod
    def _to_read(role: Role, user_count: int) -> RoleRead:
        return RoleRead(
            id=role.id,
            name=role.name,
            is_system=role.is_system,
            user_count=user_count,
            created_at=role.created_at,
        )

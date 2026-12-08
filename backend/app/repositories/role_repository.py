from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models import Role, User, UserRole


class RoleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, role_id: int) -> Role | None:
        return self.db.get(Role, role_id)

    def get_by_name(self, name: UserRole) -> Role:
        role = self.db.scalar(select(Role).where(Role.name == name.value))
        if role is None:
            raise RuntimeError(f"Role '{name.value}' is missing. Run `alembic upgrade head`.")
        return role

    def name_exists(self, name: str, exclude_id: int | None = None) -> bool:
        conditions = [Role.name == name]
        if exclude_id is not None:
            conditions.append(Role.id != exclude_id)
        return bool(self.db.scalar(select(exists().where(*conditions))))

    def list_with_user_counts(self) -> list[tuple[Role, int]]:
        stmt = (
            select(Role, func.count(User.id))
            .outerjoin(User, User.role_id == Role.id)
            .group_by(Role.id)
            .order_by(Role.id)
        )
        return [(role, count) for role, count in self.db.execute(stmt).all()]

    def user_count(self, role_id: int) -> int:
        return self.db.scalar(select(func.count(User.id)).where(User.role_id == role_id)) or 0

    def add(self, role: Role) -> Role:
        self.db.add(role)
        self.db.flush()
        return role

    def delete(self, role: Role) -> None:
        self.db.delete(role)
        self.db.flush()

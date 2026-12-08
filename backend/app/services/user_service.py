from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models import Role, User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas import (
    Page,
    Pagination,
    PasswordReset,
    UserCreate,
    UserFilters,
    UserRead,
    UserUpdate,
)
from app.utils.datetime_utils import utc_now


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.roles = RoleRepository(db)

    def get(self, user_id: int) -> User:
        user = self.repo.get(user_id)
        if user is None:
            raise NotFoundError(f"User with id {user_id} was not found.", code="USER_NOT_FOUND")
        return user

    def search(self, filters: UserFilters, pagination: Pagination) -> Page[UserRead]:
        items, total = self.repo.search(filters, pagination.offset, pagination.page_size)
        return Page[UserRead].build(
            items=[UserRead.model_validate(u) for u in items],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )

    def create(self, data: UserCreate) -> User:
        self._ensure_email_available(data.email)
        user = self.repo.add(
            User(
                full_name=data.full_name,
                email=data.email,
                password_hash=hash_password(data.password),
                role=self._get_role(data.role_id),
                is_active=data.is_active,
            )
        )
        return self._commit(user)

    def update(self, user_id: int, data: UserUpdate, actor: User) -> User:
        user = self.get(user_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return user

        new_role = self._get_role(changes["role_id"]) if "role_id" in changes else user.role
        new_active = changes.get("is_active", user.is_active)
        role_changes = new_role.id != user.role_id
        deactivates = user.is_active and not new_active

        if user.id == actor.id and (role_changes or deactivates):
            raise BusinessRuleError(
                "You cannot change your own role or disable your own account.",
                code="SELF_MODIFICATION",
            )
        loses_admin = user.is_admin and user.is_active and (not new_active or new_role.name != user.role_name)
        if loses_admin:
            self._ensure_another_active_admin(user.id)

        if "email" in changes and changes["email"] != user.email.lower():
            self._ensure_email_available(changes["email"], exclude_id=user.id)

        if "full_name" in changes:
            user.full_name = changes["full_name"]
        if "email" in changes:
            user.email = changes["email"]
        user.role = new_role
        user.is_active = new_active
        if deactivates:
            RefreshTokenRepository(self.db).revoke_all_for_user(user.id, utc_now())
        return self._commit(user)

    def reset_password(self, user_id: int, data: PasswordReset) -> User:
        user = self.get(user_id)
        user.password_hash = hash_password(data.password)
        RefreshTokenRepository(self.db).revoke_all_for_user(user.id, utc_now())
        return self._commit(user)

    def delete(self, user_id: int, actor: User) -> None:
        user = self.get(user_id)
        if user.id == actor.id:
            raise BusinessRuleError("You cannot delete your own account.", code="SELF_MODIFICATION")
        if self.repo.has_bookings(user.id):
            raise ConflictError(
                "This user has bookings and cannot be deleted. Disable the account instead "
                "to keep their booking history.",
                code="USER_HAS_BOOKINGS",
            )
        if user.is_admin and user.is_active:
            self._ensure_another_active_admin(user.id)
        self.repo.delete(user)
        self.db.commit()

    def _get_role(self, role_id: int) -> Role:
        role = self.roles.get(role_id)
        if role is None:
            raise BusinessRuleError(f"Role with id {role_id} does not exist.", code="INVALID_ROLE")
        return role

    def _ensure_email_available(self, email: str, exclude_id: int | None = None) -> None:
        if self.repo.email_exists(email, exclude_id=exclude_id):
            raise ConflictError("An account with this email already exists.", code="EMAIL_TAKEN")

    def _ensure_another_active_admin(self, user_id: int) -> None:
        if not self.repo.lock_other_active_admin_ids(exclude_id=user_id):
            raise BusinessRuleError(
                "This is the last active administrator. Make another user an admin first.",
                code="LAST_ADMIN",
            )

    def _commit(self, user: User) -> User:
        self.db.commit()
        self.db.refresh(user)
        return user

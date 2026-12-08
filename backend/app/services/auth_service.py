from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models import RefreshToken, User, UserRole
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserRead
from app.utils.datetime_utils import utc_now


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)

    def register(self, data: RegisterRequest) -> User:
        if self.users.email_exists(data.email):
            raise ConflictError("An account with this email already exists.", code="EMAIL_TAKEN")
        user = self.users.add(
            User(
                full_name=data.full_name,
                email=data.email,
                password_hash=hash_password(data.password),
                role=self.roles.get_by_name(UserRole.USER),
            )
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, data: LoginRequest) -> TokenResponse:
        user = self.users.get_by_email(data.email)
        password_ok = verify_password(data.password, user.password_hash if user else None)
        if user is None or not password_ok:
            raise UnauthorizedError("Invalid email or password.", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise ForbiddenError("This account has been disabled.", code="ACCOUNT_DISABLED")
        self.refresh_tokens.delete_stale_for_user(user.id, utc_now())
        return self._issue_tokens(user)

    def refresh(self, data: RefreshRequest) -> TokenResponse:
        stored = self.refresh_tokens.get_by_hash(hash_token(data.refresh_token), for_update=True)
        now = utc_now()
        if stored is None or stored.revoked_at is not None:
            raise UnauthorizedError(
                "Your session is invalid. Please log in again.", code="INVALID_REFRESH_TOKEN"
            )
        if stored.expires_at <= now:
            raise UnauthorizedError(
                "Your session has expired. Please log in again.", code="REFRESH_TOKEN_EXPIRED"
            )
        user = stored.user
        if not user.is_active:
            self.refresh_tokens.revoke_all_for_user(user.id, now)
            self.db.commit()
            raise ForbiddenError("This account has been disabled.", code="ACCOUNT_DISABLED")
        stored.revoked_at = now
        return self._issue_tokens(user)

    def logout(self, data: RefreshRequest) -> None:
        stored = self.refresh_tokens.get_by_hash(hash_token(data.refresh_token), for_update=True)
        if stored is not None and stored.revoked_at is None:
            stored.revoked_at = utc_now()
            self.db.commit()

    def user_from_token(self, token: str) -> User:
        user_id = decode_access_token(token)
        user = self.users.get(user_id) if user_id is not None else None
        if user is None:
            raise UnauthorizedError("Your session is invalid or has expired. Please log in again.")
        if not user.is_active:
            raise ForbiddenError("This account has been disabled.", code="ACCOUNT_DISABLED")
        return user

    def _issue_tokens(self, user: User) -> TokenResponse:
        access_token, expires_in = create_access_token(user.id, user.role_name)
        refresh_token, token_hash, expires_at, refresh_expires_in = create_refresh_token()
        self.refresh_tokens.add(RefreshToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at))
        self.db.commit()
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            refresh_expires_in=refresh_expires_in,
            user=UserRead.model_validate(user),
        )

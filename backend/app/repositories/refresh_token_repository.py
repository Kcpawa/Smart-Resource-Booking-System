from datetime import datetime

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from app.models import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_hash(self, token_hash: str, for_update: bool = False) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        if for_update:
            stmt = stmt.with_for_update(of=RefreshToken)
        return self.db.scalar(stmt)

    def add(self, token: RefreshToken) -> RefreshToken:
        self.db.add(token)
        self.db.flush()
        return token

    def revoke_all_for_user(self, user_id: int, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def delete_stale_for_user(self, user_id: int, now: datetime) -> None:
        self.db.execute(
            delete(RefreshToken).where(
                RefreshToken.user_id == user_id,
                or_(RefreshToken.expires_at <= now, RefreshToken.revoked_at.is_not(None)),
            )
        )

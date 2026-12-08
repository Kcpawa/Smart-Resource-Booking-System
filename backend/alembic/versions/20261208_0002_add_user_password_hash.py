from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    existing_users = conn.execute(sa.text("SELECT count(*) FROM users")).scalar_one()
    if existing_users:
        raise RuntimeError(
            f"users table has {existing_users} row(s) without passwords. "
            "Delete them or set passwords manually before applying this migration."
        )
    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=False))


def downgrade() -> None:
    op.drop_column("users", "password_hash")

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES = [
    {"id": 1, "name": "ADMIN"},
    {"id": 2, "name": "USER"},
]


def upgrade() -> None:
    roles = op.create_table(
        "roles",
        sa.Column("id", sa.SmallInteger, primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_roles_name"),
    )
    op.bulk_insert(roles, ROLES)

    op.add_column("users", sa.Column("role_id", sa.SmallInteger, nullable=True))
    op.execute("UPDATE users SET role_id = roles.id FROM roles WHERE roles.name = users.role::text")
    op.alter_column("users", "role_id", nullable=False)
    op.create_foreign_key(
        "fk_users_role_id_roles", "users", "roles", ["role_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index("ix_users_role_id", "users", ["role_id"])

    op.drop_column("users", "role")
    op.execute("DROP TYPE user_role")


def downgrade() -> None:
    user_role = postgresql.ENUM("ADMIN", "USER", name="user_role")
    user_role.create(op.get_bind())
    op.add_column(
        "users",
        sa.Column("role", user_role, server_default="USER", nullable=False),
    )
    op.execute("UPDATE users SET role = roles.name::user_role FROM roles WHERE roles.id = users.role_id")

    op.drop_index("ix_users_role_id", table_name="users")
    op.drop_constraint("fk_users_role_id_roles", "users", type_="foreignkey")
    op.drop_column("users", "role_id")
    op.drop_table("roles")

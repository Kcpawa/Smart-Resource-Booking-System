from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

user_role = postgresql.ENUM("ADMIN", "USER", name="user_role", create_type=False)
resource_type = postgresql.ENUM(
    "MEETING_ROOM", "CONFERENCE_HALL", "WORKSTATION", "EQUIPMENT", "OTHER",
    name="resource_type", create_type=False,
)
resource_status = postgresql.ENUM(
    "ACTIVE", "INACTIVE", "MAINTENANCE", name="resource_status", create_type=False
)
booking_status = postgresql.ENUM(
    "PENDING", "CONFIRMED", "CANCELLED", name="booking_status", create_type=False
)
booking_action = postgresql.ENUM(
    "CREATED", "UPDATED", "STATUS_CHANGED", "CANCELLED", name="booking_action", create_type=False
)
ALL_ENUMS = (user_role, resource_type, resource_status, booking_status, booking_action)

TABLES_WITH_UPDATED_AT = ("users", "resources", "bookings")


def _id() -> sa.Column:
    return sa.Column("id", sa.BigInteger, sa.Identity(always=False), primary_key=True)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    bind = op.get_bind()
    for enum_type in ALL_ENUMS:
        enum_type.create(bind, checkfirst=True)

    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    op.create_table(
        "users",
        _id(),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("role", user_role, server_default="USER", nullable=False),
        sa.Column("is_active", sa.Boolean, server_default=sa.true(), nullable=False),
        *_timestamps(),
    )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)

    op.create_table(
        "resources",
        _id(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("type", resource_type, nullable=False),
        sa.Column("location", sa.String(200), nullable=False),
        sa.Column("capacity", sa.Integer, nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("status", resource_status, server_default="ACTIVE", nullable=False),
        *_timestamps(),
        sa.CheckConstraint("capacity > 0", name="capacity_positive"),
        sa.CheckConstraint("char_length(trim(name)) > 0", name="name_not_blank"),
    )
    op.create_index("uq_resources_name_lower", "resources", [sa.text("lower(name)")], unique=True)
    op.create_index("ix_resources_type_status", "resources", ["type", "status"])

    op.create_table(
        "bookings",
        _id(),
        sa.Column("resource_id", sa.BigInteger, sa.ForeignKey("resources.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("notes", sa.Text),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", booking_status, server_default="PENDING", nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("cancellation_reason", sa.String(500)),
        sa.Column("version", sa.Integer, server_default=sa.text("1"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("end_time > start_time", name="end_after_start"),
        sa.CheckConstraint(
            "(status = 'CANCELLED') = (cancelled_at IS NOT NULL)",
            name="cancelled_at_matches_status",
        ),
    )
    op.execute(
        """
        ALTER TABLE bookings
        ADD CONSTRAINT ex_bookings_no_overlap
        EXCLUDE USING gist (
            resource_id WITH =,
            tstzrange(start_time, end_time, '[)') WITH &&
        ) WHERE (status <> 'CANCELLED')
        """
    )
    op.create_index("ix_bookings_resource_id_start_time", "bookings", ["resource_id", "start_time"])
    op.create_index("ix_bookings_user_id_start_time", "bookings", ["user_id", "start_time"])
    op.create_index("ix_bookings_status_start_time", "bookings", ["status", "start_time"])

    op.create_table(
        "booking_history",
        _id(),
        sa.Column("booking_id", sa.BigInteger, sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", booking_action, nullable=False),
        sa.Column("from_status", booking_status),
        sa.Column("to_status", booking_status),
        sa.Column("changed_by_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("changes", postgresql.JSONB),
        sa.Column("note", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_booking_history_booking_id_created_at", "booking_history", ["booking_id", "created_at"]
    )

    for table in TABLES_WITH_UPDATED_AT:
        op.execute(
            f"CREATE TRIGGER trg_{table}_set_updated_at BEFORE UPDATE ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )


def downgrade() -> None:
    for table in TABLES_WITH_UPDATED_AT:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_set_updated_at ON {table}")

    op.drop_table("booking_history")
    op.drop_table("bookings")
    op.drop_table("resources")
    op.drop_table("users")

    bind = op.get_bind()
    for enum_type in reversed(ALL_ENUMS):
        enum_type.drop(bind, checkfirst=True)

    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")

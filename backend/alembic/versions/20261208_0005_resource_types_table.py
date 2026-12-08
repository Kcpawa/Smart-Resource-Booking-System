from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEED = [
    (1, "Meeting Room", "door", "MEETING_ROOM"),
    (2, "Conference Hall", "presentation", "CONFERENCE_HALL"),
    (3, "Workstation", "monitor", "WORKSTATION"),
    (4, "Equipment", "package", "EQUIPMENT"),
    (5, "Other", "shapes", "OTHER"),
]
ENUM_VALUES = tuple(code for *_, code in SEED)


def _code_case() -> str:
    whens = " ".join(f"WHEN {id_} THEN '{code}'" for id_, _, _, code in SEED)
    return f"CASE resource_types.id {whens} ELSE 'OTHER' END"


def upgrade() -> None:
    op.create_table(
        "resource_types",
        sa.Column("id", sa.SmallInteger, sa.Identity(always=False), primary_key=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("icon", sa.String(30), server_default="shapes", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("char_length(trim(name)) > 0", name="ck_resource_types_name_not_blank"),
    )
    op.create_index(
        "uq_resource_types_name_lower", "resource_types", [sa.text("lower(name)")], unique=True
    )
    for id_, name, icon, _ in SEED:
        op.execute(
            sa.text("INSERT INTO resource_types (id, name, icon) VALUES (:id, :name, :icon)").bindparams(
                id=id_, name=name, icon=icon
            )
        )
    op.execute("SELECT setval(pg_get_serial_sequence('resource_types', 'id'), (SELECT max(id) FROM resource_types))")

    op.add_column("resources", sa.Column("type_id", sa.SmallInteger, nullable=True))
    op.execute(
        f"UPDATE resources SET type_id = resource_types.id FROM resource_types "
        f"WHERE ({_code_case()}) = resources.type::text"
    )
    op.alter_column("resources", "type_id", nullable=False)
    op.create_foreign_key(
        "fk_resources_type_id_resource_types",
        "resources",
        "resource_types",
        ["type_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.drop_index("ix_resources_type_status", table_name="resources")
    op.create_index("ix_resources_type_id_status", "resources", ["type_id", "status"])
    op.drop_column("resources", "type")
    op.execute("DROP TYPE resource_type")


def downgrade() -> None:
    resource_type = postgresql.ENUM(*ENUM_VALUES, name="resource_type")
    resource_type.create(op.get_bind())
    op.add_column("resources", sa.Column("type", resource_type, server_default="OTHER", nullable=False))
    op.execute(
        f"UPDATE resources SET type = ({_code_case()})::resource_type "
        f"FROM resource_types WHERE resource_types.id = resources.type_id"
    )
    op.alter_column("resources", "type", server_default=None)
    op.drop_index("ix_resources_type_id_status", table_name="resources")
    op.create_index("ix_resources_type_status", "resources", ["type", "status"])
    op.drop_constraint("fk_resources_type_id_resource_types", "resources", type_="foreignkey")
    op.drop_column("resources", "type_id")
    op.drop_table("resource_types")

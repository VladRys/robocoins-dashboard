"""Add an autoincrementing ID to existing student reward purchases."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TABLE = "student_purchased_rewards"
ID_SEQUENCE = "student_purchased_rewards_id_seq"
PRIMARY_KEY = "student_purchased_rewards_pkey"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return

    columns = {column["name"] for column in inspector.get_columns(TABLE)}
    if "id" not in columns:
        if bind.dialect.name != "postgresql":
            raise RuntimeError(
                "Adding the purchased reward ID to an existing table currently "
                "requires PostgreSQL."
            )
        op.add_column(TABLE, sa.Column("id", sa.Integer(), nullable=True))
        op.execute(sa.text(f"CREATE SEQUENCE IF NOT EXISTS {ID_SEQUENCE}"))
        op.execute(
            sa.text(
                f"UPDATE {TABLE} SET id = nextval('{ID_SEQUENCE}') WHERE id IS NULL"
            )
        )
        op.execute(
            sa.text(
                f"ALTER TABLE {TABLE} ALTER COLUMN id "
                f"SET DEFAULT nextval('{ID_SEQUENCE}')"
            )
        )
        op.execute(sa.text(f"ALTER SEQUENCE {ID_SEQUENCE} OWNED BY {TABLE}.id"))
        op.alter_column(TABLE, "id", nullable=False)

    inspector = sa.inspect(bind)
    primary_key = inspector.get_pk_constraint(TABLE)
    if primary_key.get("constrained_columns") != ["id"]:
        old_name = primary_key.get("name")
        if old_name:
            op.drop_constraint(old_name, TABLE, type_="primary")
        op.create_primary_key(PRIMARY_KEY, TABLE, ["id"])

    if bind.dialect.name == "postgresql":
        op.execute(
            sa.text(
                f"SELECT setval('{ID_SEQUENCE}', "
                f"COALESCE((SELECT MAX(id) FROM {TABLE}), 0) + 1, false)"
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return

    primary_key = inspector.get_pk_constraint(TABLE)
    old_name = primary_key.get("name")
    if old_name:
        op.drop_constraint(old_name, TABLE, type_="primary")
    op.drop_column(TABLE, "id")
    op.create_primary_key(
        PRIMARY_KEY,
        TABLE,
        ["student_id", "reward_id"],
    )

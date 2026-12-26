"""Add available stock to physical rewards."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2d3e4f5a6b7"
down_revision: Union[str, Sequence[str], None] = (
    "a0b1c2d3e4f5",
    "d4e5f6a7b8c9",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "available_quantity" not in {
        column["name"] for column in inspector.get_columns("rewards")
    }:
        with op.batch_alter_table("rewards") as batch_op:
            batch_op.add_column(sa.Column("available_quantity", sa.Integer(), nullable=True))
    op.execute("UPDATE rewards SET available_quantity = 0 WHERE type = 'reward' AND available_quantity IS NULL")
    with op.batch_alter_table("rewards") as batch_op:
        checks = {constraint["name"] for constraint in inspector.get_check_constraints("rewards")}
        if "ck_rewards_available_quantity_nonnegative" not in checks:
            batch_op.create_check_constraint(
                "ck_rewards_available_quantity_nonnegative",
                "available_quantity IS NULL OR available_quantity >= 0",
            )


def downgrade() -> None:
    with op.batch_alter_table("rewards") as batch_op:
        batch_op.drop_constraint("ck_rewards_available_quantity_nonnegative", type_="check")
        batch_op.drop_column("available_quantity")

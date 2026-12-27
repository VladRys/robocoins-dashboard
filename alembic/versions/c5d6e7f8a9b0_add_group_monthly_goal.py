"""Add the monthly goal to groups."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c5d6e7f8a9b0"
down_revision: Union[str, Sequence[str], None] = "c2d3e4f5a6b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("groups")}
    if "group_monthly_goal" not in columns:
        op.add_column(
            "groups",
            sa.Column("group_monthly_goal", sa.Integer(), nullable=True),
        )


def downgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("groups")}
    if "group_monthly_goal" in columns:
        op.drop_column("groups", "group_monthly_goal")

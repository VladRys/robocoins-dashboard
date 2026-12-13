"""Create student reward purchase records."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("student_purchased_rewards"):
        op.create_table(
            "student_purchased_rewards",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("student_id", sa.Integer(), nullable=False),
            sa.Column("reward_id", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["reward_id"], ["rewards.id"], ondelete="CASCADE"),
            sa.CheckConstraint(
                "status IN ('purchased', 'waiting_for_activation')",
                name="purchased_reward_status",
            ),
        )
        inspector = sa.inspect(bind)

    index_names = {index["name"] for index in inspector.get_indexes("student_purchased_rewards")}
    if "ix_student_purchased_rewards_student_id" not in index_names:
        op.create_index(
            "ix_student_purchased_rewards_student_id",
            "student_purchased_rewards",
            ["student_id"],
        )


def downgrade() -> None:
    op.drop_index(
        "ix_student_purchased_rewards_student_id",
        table_name="student_purchased_rewards",
    )
    op.drop_table("student_purchased_rewards")

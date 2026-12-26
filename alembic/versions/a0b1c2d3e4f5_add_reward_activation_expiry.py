"""Track privilege activation and its four-week expiry."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a0b1c2d3e4f5"
down_revision: Union[str, Sequence[str], None] = "z9b0c1d2e3f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TABLE = "student_purchased_rewards"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return

    columns = {column["name"] for column in inspector.get_columns(TABLE)}
    if "activated_at" not in columns:
        op.add_column(TABLE, sa.Column("activated_at", sa.DateTime(), nullable=True))
    if "expires_at" not in columns:
        op.add_column(TABLE, sa.Column("expires_at", sa.DateTime(), nullable=True))
    if "activated_by_teacher_id" not in columns:
        op.add_column(TABLE, sa.Column("activated_by_teacher_id", sa.Integer(), nullable=True))

    constraints = {
        constraint["name"]: constraint
        for constraint in inspector.get_check_constraints(TABLE)
    }
    if "purchased_reward_status" in constraints or "activated_by_teacher_id" not in columns:
        with op.batch_alter_table(TABLE) as batch_op:
            if "purchased_reward_status" in constraints:
                batch_op.drop_constraint("purchased_reward_status", type_="check")
            batch_op.create_check_constraint(
                "purchased_reward_status",
                "status IN ('purchased', 'waiting_for_activation', 'activated', 'expired')",
            )
            if "activated_by_teacher_id" not in columns:
                batch_op.create_foreign_key(
                    "fk_student_purchased_rewards_activated_by_teacher_id_users",
                    "users",
                    ["activated_by_teacher_id"],
                    ["id"],
                    ondelete="SET NULL",
                )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return

    with op.batch_alter_table(TABLE) as batch_op:
        if "purchased_reward_status" in {
            constraint["name"] for constraint in inspector.get_check_constraints(TABLE)
        }:
            batch_op.drop_constraint("purchased_reward_status", type_="check")
            batch_op.create_check_constraint(
                "purchased_reward_status",
                "status IN ('purchased', 'waiting_for_activation')",
            )
        if "activated_by_teacher_id" in {
            column["name"] for column in inspector.get_columns(TABLE)
        }:
            batch_op.drop_constraint(
                "fk_student_purchased_rewards_activated_by_teacher_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("activated_by_teacher_id")
        for column in ("expires_at", "activated_at"):
            if column in {item["name"] for item in inspector.get_columns(TABLE)}:
                batch_op.drop_column(column)

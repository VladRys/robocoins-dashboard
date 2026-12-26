from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum as SqlEnum, Integer, String, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship

from app.core.database import Base
from app.core.enums import CourseCategory, PurchasedRewardStatus, RewardType

class Reward(Base):
    __tablename__ = "rewards"
    __table_args__ = (
        CheckConstraint(
            "(type = 'privilege' AND course_category IS NULL) OR type = 'reward'",
            name="ck_rewards_type_course_category",
        ),
        CheckConstraint(
            "available_quantity IS NULL OR available_quantity >= 0",
            name="ck_rewards_available_quantity_nonnegative",
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    # NULL means unlimited. Admins set a number for physical reward stock.
    available_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    type: Mapped[RewardType] = mapped_column(
        SqlEnum(
            RewardType,
            name="reward_type",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda types: [reward_type.value for reward_type in types],
        ),
        nullable=False,
        default=RewardType.REWARD,
    )
    course_category: Mapped[CourseCategory | None] = mapped_column(
        SqlEnum(
            CourseCategory,
            name="reward_course_category",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda categories: [category.value for category in categories],
        ),
        nullable=True,
    )
    # TODO: mb add server-side icon
    # TODO: also add unique rewards depends on course

class StudentPurchasedReward(Base):
    __tablename__ = "student_purchased_rewards"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    reward_id: Mapped[int] = mapped_column(ForeignKey("rewards.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[PurchasedRewardStatus] = mapped_column(
        SqlEnum(
            PurchasedRewardStatus,
            name="purchased_reward_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        nullable=False,
        default=PurchasedRewardStatus.PURCHASED,
    )
    activated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    activated_by_teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

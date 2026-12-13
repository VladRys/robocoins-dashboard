from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import or_, select

from app.models.reward import Reward, StudentPurchasedReward
from app.core.enums import CourseCategory, PurchasedRewardStatus

class RewardRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_reward(self, reward: Reward) -> Reward:
        self.session.add(reward)
        await self.session.commit()
        created_reward = await self.get_reward_by_id(reward.id)
        if created_reward is None:
            raise RuntimeError("Reward was not available after being created")
        
        return created_reward

    async def remove_reward(self, reward_id: int):
        reward = await self.get_reward_by_id(reward_id)
        if reward:
            await self.session.delete(reward)
            await self.session.commit()

    async def get_reward_by_id(self, reward_id: int) -> Reward | None:
        return await self.session.get(Reward, reward_id)

    async def get_reward_by_name(self, reward_name: str) -> Reward | None:
        rewards = await self.get_rewards_by_name(reward_name)
        return rewards[0] if len(rewards) == 1 else None

    async def get_rewards_by_name(self, reward_name: str) -> list[Reward]:
        result = await self.session.execute(
            select(Reward).where(Reward.name == reward_name).order_by(Reward.id)
        )
        return list(result.scalars().all())

    async def get_all_rewards(self, course_category: CourseCategory | None = None) -> list[Reward]:
        query = select(Reward)
        if course_category is not None:
            query = query.where(
                or_(Reward.course_category.is_(None), Reward.course_category == course_category)
            )
        rewards = await self.session.execute(query.order_by(Reward.price))
        return list(rewards.scalars().all())

    async def get_rewards_for_student(self, student_id: int) -> list[Reward]:
        from app.models.course import Course
        from app.models.group import Group, student_groups

        student_categories = select(Course.category).join(
            Group, Group.course_id == Course.id
        ).join(
            student_groups, student_groups.c.group_id == Group.id
        ).where(student_groups.c.student_id == student_id)
        rewards = await self.session.execute(
            select(Reward)
            .where(
                or_(
                    Reward.course_category.is_(None),
                    Reward.course_category.in_(student_categories),
                )
            )
            .order_by(Reward.price)
        )
        return list(rewards.scalars().all())
    
    async def record_reward_purchase(self, student_id: int, reward_id: int, status: PurchasedRewardStatus = PurchasedRewardStatus.PURCHASED) -> None:
        student_reward = StudentPurchasedReward(student_id=student_id, reward_id=reward_id, status=status.value)
        self.session.add(student_reward)
        await self.session.commit()

    async def get_student_purchases(
        self, student_id: int
    ) -> list[tuple[StudentPurchasedReward, Reward]]:
        result = await self.session.execute(
            select(StudentPurchasedReward, Reward)
            .join(Reward, Reward.id == StudentPurchasedReward.reward_id)
            .where(StudentPurchasedReward.student_id == student_id)
            .order_by(StudentPurchasedReward.id.desc())
        )
        return list(result.all())

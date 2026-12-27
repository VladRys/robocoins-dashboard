import calendar
import math
from datetime import datetime, timezone

from app.repositories.group import GroupRepository
from app.schemas.group import GroupCreateRequest

class GroupService:
    def __init__(self, db, repository: GroupRepository):
        self.repository = repository

    async def get_group_by_id(self, group_id: int):
        return await self.repository.get_group_by_id(group_id)

    async def is_teacher_assigned_to_group(
        self,
        group_id: int,
        teacher_id: int,
    ) -> bool:
        return await self.repository.is_teacher_assigned_to_group(group_id, teacher_id)

    async def create_group(self, request: GroupCreateRequest):
        await self._validate_teacher_ids(request.teacher_ids)
        return await self.repository.create_group(request)
    
    async def get_groups_by_course_id(self, course_id: int):
        return await self.repository.get_groups_by_course_id(course_id)

    async def get_groups_by_teacher_and_course(
        self,
        teacher_id: int,
        course_id: int,
    ):
        return await self.repository.get_groups_by_teacher_and_course(
            teacher_id,
            course_id,
        )

    async def get_groups_by_teacher(self, teacher_id: int):
        return await self.repository.get_groups_by_teacher(teacher_id)
    
    async def get_group_by_name(self, name: str):
        return await self.repository.get_group_by_name(name)

    async def assign_group_teachers(self, group_id: int, teacher_ids: list[int]):
        await self._validate_teacher_ids(teacher_ids)
        return await self.repository.assign_group_teachers(group_id, teacher_ids)

    async def assign_group_student(self, group_id: int, student_id: int):
        return await self.repository.assign_group_student(group_id, student_id)

    async def remove_group_student(self, group_id: int, student_id: int):
        return await self.repository.remove_group_student(group_id, student_id)

    async def _validate_teacher_ids(self, teacher_ids: list[int]) -> None:
        if len(teacher_ids) > 2:
            raise ValueError("A group can have at most two teachers")
        if len(set(teacher_ids)) != len(teacher_ids):
            raise ValueError("Teacher IDs must be unique")
        existing_ids = await self.repository.get_existing_teacher_ids(teacher_ids)
        if existing_ids != set(teacher_ids):
            raise ValueError("One or more teachers were not found")

    async def update_group_monthly_goal(self, group_id: int, monthly_goal: int | None):
        """Update the monthly goal for a specific group."""
        return await self.repository.update_group_monthly_goal(group_id, monthly_goal)

    async def generate_group_monthly_goal(self, group_id: int) -> int:
        """Project the group's current earning pace through month end and add a buffer."""
        group = await self.get_group_by_id(group_id)
        if group is None:
            raise ValueError("Group was not found")

        now = datetime.now(timezone.utc)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        days_in_month = calendar.monthrange(now.year, now.month)[1]
        if now.month == 12:
            month_end = month_start.replace(year=now.year + 1, month=1)
        else:
            month_end = month_start.replace(month=now.month + 1)

        earned = await self.repository.get_group_earned_coins_between(
            group_id,
            month_start,
            month_end,
        )
        elapsed_days = max((now - month_start).total_seconds() / 86400, 1 / 24)
        projected_monthly_earnings = earned / elapsed_days * days_in_month
        monthly_goal = math.ceil(projected_monthly_earnings) + 5
        updated_group = await self.repository.update_group_monthly_goal(
            group_id,
            monthly_goal,
        )
        if updated_group is None:
            raise ValueError("Group was not found")
        return updated_group.group_monthly_goal

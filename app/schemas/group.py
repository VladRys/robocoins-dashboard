from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.schemas.base import APIResponse
from app.schemas.student import StudentProfileResponse

class GroupCreateRequest(BaseModel):
    name: str = Field(..., description="Name of the group")
    course_id: int = Field(..., description="ID of the associated course")
    teacher_ids: list[int] = Field(
        default_factory=list,
        max_length=2,
        description="One or two teacher user IDs",
    )

    @field_validator("teacher_ids")
    @classmethod
    def teacher_ids_must_be_unique(cls, teacher_ids: list[int]) -> list[int]:
        if len(set(teacher_ids)) != len(teacher_ids):
            raise ValueError("Teacher IDs must be unique")
        return teacher_ids


class GroupStudentAssignmentRequest(BaseModel):
    student_id: int = Field(gt=0)


class GroupResponse(APIResponse):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    course_id: int
    group_monthly_goal: int | None = None
    students: list[StudentProfileResponse] = Field(
        default_factory=list,
        description="Students in the group",
    )
    students_count: int = 0
    teacher_ids: list[int] = Field(
        default_factory=list,
        description="User IDs of the group's teachers",
    )
    
class CourseGroupResponse(APIResponse):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    course_id: int
    group_monthly_goal: int | None = None
    students_count: int = 0
    teacher_ids: list[int] = Field(
        default_factory=list,
        description="User IDs of the group's teachers",
    )

class GroupMonthlyGoalUpdateRequest(BaseModel):
    monthly_goal: int | None = Field(
        default=None,
        gt=0,
        description="The new monthly goal, or null to generate it from the group's earning pace",
    )

class GroupMonthlyGoalUpdateResponse(APIResponse):
    model_config = ConfigDict(from_attributes=True)
    group_id: int
    monthly_goal: int | None = Field(
        default=None,
        description="The updated monthly goal for the group, or None if not set",
    )

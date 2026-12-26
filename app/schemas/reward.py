from datetime import datetime

from pydantic import BaseModel, ConfigDict, model_validator

from app.core.enums import CourseCategory, PurchasedRewardStatus, RewardType
from app.schemas.base import APIResponse

class RewardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: int
    available_quantity: int | None = None
    description: str | None
    type: RewardType
    course_category: CourseCategory | None

class CreateRewardRequest(BaseModel):
    name: str
    price: int
    description: str | None = None
    type: RewardType
    course_category: CourseCategory | None = None
    available_quantity: int | None = None

    @model_validator(mode="after")
    def validate_type_course(self):
        if self.type == RewardType.PRIVILEGE and self.course_category is not None:
            raise ValueError("Privileges are available for all courses and cannot be assigned to one category")
        if self.available_quantity is not None and self.available_quantity < 0:
            raise ValueError("Available quantity cannot be negative")
        if self.type == RewardType.PRIVILEGE and self.available_quantity is not None:
            raise ValueError("Privileges cannot have limited stock")
        return self


class RewardStockUpdateRequest(BaseModel):
    available_quantity: int | None

    @model_validator(mode="after")
    def validate_quantity(self):
        if self.available_quantity is not None and self.available_quantity < 0:
            raise ValueError("Available quantity cannot be negative")
        return self

class RewardCreationResponse(APIResponse):
    reward: RewardResponse


class RewardProgressResponse(APIResponse):
    balance: float
    current_goal: RewardResponse | None
    coins_remaining: float | None
    progress_percent: float | None

class RewardBuyResponse(APIResponse):
    reward: RewardResponse
    message: str


class StudentPurchasedRewardResponse(BaseModel):
    id: int
    reward_id: int
    reward_name: str
    price: int
    status: PurchasedRewardStatus
    activated_at: datetime | None = None
    expires_at: datetime | None = None
    
class RewardBuyRequest(BaseModel):
    reward_id: int
    student_id: int

class RewardActivationResponse(APIResponse):
    reward: StudentPurchasedRewardResponse
    message: str

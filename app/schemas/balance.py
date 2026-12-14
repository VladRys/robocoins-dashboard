from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.schemas.base import APIResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.core.enums import BalanceChangeReasons, BalanceChangeType


class BalanceResponse(APIResponse):
    balance: float


class BalanceChangeRequest(BaseModel):
    reason: list[BalanceChangeReasons] = Field(default_factory=list)
    custom_amount: Decimal | None = Field(default=None, ge=Decimal("-1000000"), le=Decimal("2.0"), max_digits=9, decimal_places=1)
    custom_reason: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("reason")
    @classmethod
    def reasons_must_be_unique(
        cls,
        reasons: list[BalanceChangeReasons],
    ) -> list[BalanceChangeReasons]:
        if len(reasons) != len(set(reasons)):
            raise ValueError("Reasons must be unique")
        return reasons

    @model_validator(mode="after")
    def reasons_must_change_balance(self) -> "BalanceChangeRequest":
        if (self.custom_amount is None) != (self.custom_reason is None):
            raise ValueError("Custom amount and reason must be provided together")
        if self.custom_reason is not None:
            self.custom_reason = self.custom_reason.strip()
            if not self.custom_reason:
                raise ValueError("Custom reason cannot be blank")
        is_reward_purchase = BalanceChangeReasons.REWARD_PURCHASE in self.reason
        if self.custom_amount is not None and self.custom_amount < 0 and not is_reward_purchase:
            raise ValueError("Negative custom amounts are reserved for reward purchases")
        if is_reward_purchase and (
            self.reason != [BalanceChangeReasons.REWARD_PURCHASE]
            or self.custom_amount is None
            or self.custom_amount >= 0
        ):
            raise ValueError("Reward purchases require a negative custom amount")
        total = sum(reason.balance_delta for reason in self.reason) + float(self.custom_amount or 0)
        if total > 3 and BalanceChangeReasons.REWARD_PURCHASE not in self.reason:
            raise ValueError("Total reward per lesson cannot exceed 3 coins")
        if total == 0:
            raise ValueError("Selected reasons must change the balance")
        return self


class BalanceTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    operation: Literal["deposit", "deduct"]
    amount: float
    reason: list[str] | None
    cancelled_at: datetime | None = None
    cancelled_by_user_id: int | None = None
    created_at: datetime


class BalanceChangeResponse(APIResponse):
    balance: float
    transaction: BalanceTransactionResponse


class BalanceHistoryResponse(APIResponse):
    transactions: list[BalanceTransactionResponse]


class GroupPracticeAwardStudent(BaseModel):
    student_id: int
    balance: float
    transaction: BalanceTransactionResponse


class GroupPracticeAwardResponse(APIResponse):
    group_id: int
    affected_students: int
    students: list[GroupPracticeAwardStudent]


class BalanceChangeReasonItem(BaseModel):
    reason: BalanceChangeReasons
    type: BalanceChangeType


class BalanceChangeReasonsResponse(APIResponse):
    reasons: list[BalanceChangeReasonItem]

from fastapi import APIRouter, Depends, HTTPException, Query
from app.models.reward import Reward
from app.schemas.reward import RewardResponse, CreateRewardRequest, RewardCreationResponse, RewardBuyResponse, RewardBuyRequest, StudentPurchasedRewardResponse, RewardActivationResponse, RewardStockUpdateRequest
from app.services.balance import BalanceService
from app.services.reward import RewardService
from app.models.user import User
from app.api.dependencies import get_authenticated_admin, get_authenticated_teacher, get_authenticated_user, get_balance_service, get_reward_service, get_student_service, get_authorization_service
from app.core.enums import HttpErrorMessage
from app.core.enums import CourseCategory, AuthorizationAction
from app.services.student import StudentService
from app.services.authorization import AuthorizationService

rewards_router = APIRouter(prefix="/rewards", tags = ["rewards"])
shop_router = APIRouter(prefix="/shop", tags=["shop"])
@shop_router.get("", response_model=list[RewardResponse])
async def get_shop_rewards(
    course_category: CourseCategory | None = Query(default=None),
    rewards_service: RewardService = Depends(get_reward_service),
    _user: User = Depends(get_authenticated_user),
) -> list[RewardResponse]:
    rewards = await rewards_service.get_all_rewards(course_category)
    return [RewardResponse.model_validate(reward) for reward in rewards]


@shop_router.get("/{reward_id}", response_model=RewardResponse)
async def get_shop_reward(
    reward_id: int,
    rewards_service: RewardService = Depends(get_reward_service),
    _user: User = Depends(get_authenticated_user),
) -> RewardResponse:
    reward = await rewards_service.get_reward_by_id(reward_id)
    if reward is None:
        raise HTTPException(status_code=404, detail="Reward not found")
    return RewardResponse.model_validate(reward)

@rewards_router.get("", response_model=list[RewardResponse])
async def get_all_rewards(course_category: CourseCategory | None = Query(default=None), rewards_service: RewardService = Depends(get_reward_service)) -> list[RewardResponse]:
    rewards = await rewards_service.get_all_rewards(course_category)
    return [RewardResponse.model_validate(reward) for reward in rewards]

@rewards_router.post("", response_model = RewardCreationResponse)
async def create_reward(request: CreateRewardRequest, rewards_service: RewardService = Depends(get_reward_service), _user: User = Depends(get_authenticated_admin)):
    new_reward = await rewards_service.create_reward(reward=Reward(name=request.name, price=request.price, description=request.description, type=request.type, course_category=request.course_category, available_quantity=request.available_quantity))
    if new_reward is None:
        raise HTTPException(status_code = 500, detail=HttpErrorMessage.FAILED_TO_CREATE_REWARD)
    
    return RewardCreationResponse(
        reward = RewardResponse.model_validate(new_reward)
    )


@rewards_router.patch("/{reward_id}/stock", response_model=RewardResponse)
async def update_reward_stock(
    reward_id: int,
    request: RewardStockUpdateRequest,
    rewards_service: RewardService = Depends(get_reward_service),
    _user: User = Depends(get_authenticated_admin),
) -> RewardResponse:
    reward = await rewards_service.update_reward_stock(
        reward_id, request.available_quantity
    )
    if reward is None:
        raise HTTPException(status_code=404, detail="Physical reward not found")
    return RewardResponse.model_validate(reward)


@rewards_router.get("/purchases", response_model=list[StudentPurchasedRewardResponse])
async def get_my_reward_purchases(
    rewards_service: RewardService = Depends(get_reward_service),
    _user: User = Depends(get_authenticated_user),
):
    if _user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can view their purchases")
    purchases = await rewards_service.get_student_purchases(_user.id)
    return [
        StudentPurchasedRewardResponse(
            id=purchase.id,
            reward_id=purchase.reward_id,
            reward_name=reward.name,
            price=reward.price,
            status=purchase.status,
            activated_at=purchase.activated_at,
            expires_at=purchase.expires_at,
        )
        for purchase, reward in purchases
    ]

@rewards_router.post("/buy", response_model=RewardBuyResponse)
async def buy_reward(request: RewardBuyRequest, rewards_service: RewardService = Depends(get_reward_service), balance_service: BalanceService = Depends(get_balance_service), student_service: StudentService = Depends(get_student_service), _user: User = Depends(get_authenticated_user)):
    reward = await rewards_service.get_reward_by_id(request.reward_id)
    if reward is None:
        raise HTTPException(status_code=404, detail="Reward not found")
    
    student = await student_service.get_student_by_id(request.student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    if _user.role != "student" or _user.id != student.user_id:
        raise HTTPException(status_code=403, detail="You can only purchase rewards for your own account")
    
    reward_bought = await rewards_service.buy_reward(user=student, reward=reward, balance_service = balance_service)
    if not reward_bought:
        if student.balance >= reward.price:
            raise HTTPException(status_code=409, detail="This reward is out of stock")
        raise HTTPException(status_code=400, detail="Insufficient balance to buy the reward")
    
    return RewardBuyResponse(
        reward = RewardResponse.model_validate(reward),
        message = f"Reward {reward.name} purchased successfully"
    )

@rewards_router.post("/{student_reward_id}/activate", response_model=RewardActivationResponse)
async def activate_student_reward(
    student_reward_id: int,
    rewards_service: RewardService = Depends(get_reward_service),
    _user: User = Depends(get_authenticated_teacher),
    authorization: AuthorizationService = Depends(get_authorization_service)
):
    if not await authorization.is_allowed(
        AuthorizationAction.ACTIVATE_REWARD, _user
    ):
        raise HTTPException(status_code=403, detail="You are not authorized to activate this reward.")
    activated = await rewards_service.activate_student_reward(student_reward_id, _user.id)
    if not activated:
        raise HTTPException(status_code=400, detail="Failed to activate the reward. It may not belong to you or is already active.")
    
    return RewardActivationResponse(
        reward=StudentPurchasedRewardResponse.model_validate(activated),
        message=f"Reward with ID {student_reward_id} activated successfully."
    )

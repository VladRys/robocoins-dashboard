from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.dependencies import (
    get_authenticated_user,
    get_authenticated_teacher,
    get_optional_authenticated_user,
    get_authorization_service,
    get_reward_service,
    get_student_achievement_service,
    get_transaction_repository,
    get_streak_service,
    get_student_service,
    get_registration_service,
)
from app.api.errors import validation_error_message
from app.core.enums import AuthorizationAction, HttpErrorMessage, StatusEnum
from app.models.user import User
from app.schemas.reward import RewardResponse
from app.schemas.student import (
    StudentAvatarEditRequest,
    StudentCreateRequest,
    StudentGoalChangeRequest,
    StudentGoalChangeResponse,
    StudentNicknameEditRequest,
    StudentProfileResponse,
    StudentResponse,
    BalanceLeaderboardEntry,
    BalanceLeaderboardResponse,
    BalanceLeaderboardRankResponse,
)
from app.schemas.auth import StudentCredentialsResponse
from app.schemas.achievement import (
    AchievementResponse,
    CoinAchievementProgressItem,
    StudentAchievementProgressResponse,
)
from app.services.authorization import AuthorizationService
from app.services.reward import RewardService
from app.services.student import StudentService
from app.services.student_achievement import StudentAchievementService
from app.repositories.transaction import TransactionRepository
from app.services.streak import StreakService
from app.services.registration import RegistrationService
from app.schemas.streak import StreakResponse, LongestStreakResponse, StreakDaysUpdate

student_router = APIRouter(
    prefix="/student",
    tags=["students"],
)


@student_router.get(
    "/{student_id}/achievements",
    response_model=StudentAchievementProgressResponse,
)
async def get_student_achievement_progress(
    student_id: int,
    student_service: StudentService = Depends(get_student_service),
    achievement_service: StudentAchievementService = Depends(
        get_student_achievement_service
    ),
    transaction_repository: TransactionRepository = Depends(
        get_transaction_repository
    ),
    authorization: AuthorizationService = Depends(get_authorization_service),
    user: User = Depends(get_authenticated_user),
) -> StudentAchievementProgressResponse:
    if await student_service.get_student_by_id(student_id) is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    if not await authorization.is_allowed(
        AuthorizationAction.VIEW_STUDENT_ACHIEVEMENTS_PROGRESS,
        user,
        student_id,
    ):
        raise HTTPException(status_code=403, detail=HttpErrorMessage.FORBIDDEN)

    earned_coins = await transaction_repository.get_total_earned_coins(student_id)
    progress = await achievement_service.get_coin_earning_progress(
        student_id,
        earned_coins,
    )
    earned_daily_task_achievements = (
        await achievement_service.get_earned_daily_task_achievements(student_id)
    )
    return StudentAchievementProgressResponse(
        earned_coins=earned_coins,
        achievements=[
            CoinAchievementProgressItem(
                id=achievement.id,
                name=achievement.name,
                description=achievement.description,
                icon=achievement.icon,
                type=achievement.type,
                category=achievement.category,
                required_coins=achievement.required_coins,
                earned=earned,
                progress_percent=percent,
            )
            for achievement, earned, percent in progress
        ],
        earned_daily_task_achievements=[
            AchievementResponse.model_validate(achievement)
            for achievement in earned_daily_task_achievements
        ],
    )


@student_router.get(
    "/{student_id}/earned-achievements",
    response_model=list[AchievementResponse],
)
async def get_student_earned_achievements(
    student_id: int,
    student_service: StudentService = Depends(get_student_service),
    achievement_service: StudentAchievementService = Depends(
        get_student_achievement_service
    ),
    _user: User = Depends(get_authenticated_user),
) -> list[AchievementResponse]:
    if await student_service.get_student_by_id(student_id) is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    achievements = await achievement_service.get_earned_achievements(student_id)
    return [
        AchievementResponse.model_validate(achievement)
        for achievement in achievements
    ]


@student_router.patch("/{student_id}/change-goal", response_model=StudentGoalChangeResponse)
async def change_goal(
    student_id: int,
    request: StudentGoalChangeRequest,
    student_service: StudentService = Depends(get_student_service),
    reward_service: RewardService = Depends(get_reward_service),
    authorization: AuthorizationService = Depends(get_authorization_service),
    _user: User = Depends(get_authenticated_user),
) -> StudentGoalChangeResponse:
    student = await student_service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    can_change_goal = getattr(authorization, "is_allowed", None)
    if can_change_goal is not None and not await can_change_goal(
        AuthorizationAction.CHANGE_STUDENT_GOAL,
        _user,
        student_id,
    ):
        raise HTTPException(status_code=403, detail=HttpErrorMessage.CHANGE_STUDENT_GOAL)
    new_goal = await reward_service.get_reward_by_id(request.new_goal_reward_id)
    if new_goal is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.REWARD_NOT_FOUND)
    updated_student = await student_service.change_student_goal(
        student_id,
        new_goal.id,
        new_goal.name,
    )
    if updated_student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    return StudentGoalChangeResponse(new_goal=RewardResponse.model_validate(new_goal))

@student_router.get("/{student_id}/streak", response_model=StreakResponse)
async def get_student_streak(
    student_id: int,
    streak_service: StreakService = Depends(get_streak_service),
    _user: User = Depends(get_authenticated_user),
) -> StreakResponse:
    streak = await streak_service.get_streak(student_id)
    if streak is None:
        return StreakResponse(days=0)
    return StreakResponse.model_validate(streak)

@student_router.get("/{student_id}/longest-streak", response_model=LongestStreakResponse)
async def get_student_longest_streak(
    student_id: int,
    streak_service: StreakService = Depends(get_streak_service),
    _user: User = Depends(get_authenticated_user),
) -> LongestStreakResponse:
    streak = await streak_service.get_longest_streak(student_id)
    if streak is None:
        return LongestStreakResponse(days=0)
    return LongestStreakResponse.model_validate(streak)

@student_router.post("/{student_id}/streak/start", response_model=StreakResponse)
async def start_student_streak(
    student_id: int,
    streak_service: StreakService = Depends(get_streak_service),
    _user: User = Depends(get_authenticated_user),
) -> StreakResponse:
    streak = await streak_service.start_streak(student_id)
    return StreakResponse.model_validate(streak)

@student_router.post("/{student_id}/streak/end", response_model=StreakResponse)
async def end_student_streak(student_id: int, streak_service: StreakService = Depends(get_streak_service), _user: User = Depends(get_authenticated_user)) -> StreakResponse:
    streak = await streak_service.end_streak(student_id)
    if streak is None:
        return StreakResponse(days=0)
    return StreakResponse.model_validate(streak)

@student_router.patch("/{student_id}/streak", response_model=StreakResponse)
async def update_student_streak(
    student_id: int,
    request: StreakDaysUpdate,
    streak_service: StreakService = Depends(get_streak_service),
    student_service: StudentService = Depends(get_student_service),
    _user: User = Depends(get_authenticated_user),
) -> StreakResponse:
    if await student_service.get_student_by_id(student_id) is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    streak = await streak_service.set_streak_days(student_id, request.days)
    if streak is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    return StreakResponse.model_validate(streak)

@student_router.get("", response_model=list[StudentProfileResponse])
async def get_all_students(
    service: StudentService = Depends(get_student_service),
    _user: User = Depends(get_authenticated_user),
) -> list[StudentProfileResponse]:
    students = await service.get_all_students()
    return [StudentProfileResponse.model_validate(student) for student in students]


@student_router.get("/leaderboard/balance", response_model=BalanceLeaderboardResponse)
async def get_balance_leaderboard(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: StudentService = Depends(get_student_service),
    _user: User = Depends(get_authenticated_user),
) -> BalanceLeaderboardResponse:
    students, total = await service.get_balance_leaderboard(limit, offset)
    return BalanceLeaderboardResponse(
        entries=[
            BalanceLeaderboardEntry(
                rank=offset + index,
                student_id=student.id,
                name=student.name,
                avatar=student.avatar,
                course_names = [group.course.name for group in student.groups],
                balance=student.balance,
            )
            for index, student in enumerate(students, start=1)
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@student_router.get(
    "/leaderboard/balance/{student_id}",
    response_model=BalanceLeaderboardRankResponse,
)
async def get_balance_leaderboard_rank(
    student_id: int,
    service: StudentService = Depends(get_student_service),
    _user: User = Depends(get_authenticated_user),
) -> BalanceLeaderboardRankResponse:
    result = await service.get_balance_leaderboard_rank(student_id)
    if result is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    rank, student = result
    return BalanceLeaderboardRankResponse(
        student_id=student.id,
        student_avatar=student.avatar,
        avatar_ring=student.avatar_ring,
        name=student.name,
        rank=rank,
        balance=student.balance,
    )


@student_router.post("/register", response_model=StudentResponse)
async def create_student(
    student: StudentCreateRequest,
    service: StudentService = Depends(get_student_service),
    _user: User | None = Depends(get_optional_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
    registration_service: RegistrationService = Depends(get_registration_service),
) -> StudentResponse:
    """Create a new student. If the user is not authenticated teacher then, open registration must be enabled."""
    try:
        if not await registration_service.is_open():
            if _user is None:
                raise HTTPException(status_code=403, detail=HttpErrorMessage.OPEN_REGISTRATION_DISABLED)
            if not await authorization.is_allowed(AuthorizationAction.TEACHER_OPERATION, _user):
                raise HTTPException(status_code=403, detail=HttpErrorMessage.ONLY_TEACHERS_CAN_MODIFY)
            
        new_student = await service.create_student(student)
        
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(
                error,
                HttpErrorMessage.GROUPS_NOT_FOUND,
            ),
        ) from error

    if new_student is None:
        raise HTTPException(status_code=500, detail=HttpErrorMessage.FAILED_TO_CREATE_STUDENT)

    return StudentResponse(
        id=new_student.id,
        user_id=new_student.user_id,
        name=new_student.name,
        group_ids=[group.id for group in new_student.groups],
        course_names=list(dict.fromkeys(group.course.name for group in new_student.groups)),
        avatar=new_student.avatar,
        balance=new_student.balance,
        hash_access_key=new_student.hash_access_key,
        access_code=new_student.access_code,
        status=StatusEnum.SUCCESS,
        code=200,
    )


@student_router.get("/{student_id}", response_model=StudentProfileResponse)
async def get_student_by_id(
    student_id: int,
    service: StudentService = Depends(get_student_service),
    _user: User = Depends(get_authenticated_user),
) -> StudentProfileResponse:
    student = await service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    return StudentProfileResponse.model_validate(student)

@student_router.patch("/{student_id}/avatar", response_model=StudentProfileResponse)
async def edit_student_avatar(
    student_id: int,
    request: StudentAvatarEditRequest,
    service: StudentService = Depends(get_student_service),
    user: User = Depends(get_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
) -> StudentProfileResponse:
    student = await service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    can_edit_avatar = await authorization.is_allowed(
        AuthorizationAction.EDIT_STUDENT_AVATAR, user, student_id
    )
    if not can_edit_avatar:
        raise HTTPException(status_code=403, detail="You cannot change this student's avatar")

    updated_student = await service.update_avatar(student_id, request.new_avatar)
    if updated_student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    return StudentProfileResponse.model_validate(updated_student)

@student_router.patch("/{student_id}/access_code", response_model=StudentCredentialsResponse)
async def regenarate_student_access_code(student_id: int, service: StudentService = Depends(get_student_service), _user: User = Depends(get_authenticated_teacher), authorization: AuthorizationService = Depends(get_authorization_service)):
    student = await service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    can_change_access_code = await authorization.is_allowed(AuthorizationAction.SHOW_STUDENT_CREDENTIALS, _user, student_id)
    if not can_change_access_code:
        raise HTTPException(status_code=403, detail=HttpErrorMessage.ONLY_GROUP_STUDENT_TEACHER_CAN_DO)

    updated_student = await service.update_student_access_code(student_id)
    if updated_student is None:
        raise HTTPException(status_code=500, detail=HttpErrorMessage.SOMETHING_WENT_WRONG)
    
    return StudentCredentialsResponse(
        user_id = updated_student.user_id,
        name = updated_student.name,
        access_code= updated_student.access_code
    )
    
@student_router.patch("/{student_id}/nickname", response_model=StudentProfileResponse)
async def edit_student_nickname(
    student_id: int,
    request: StudentNicknameEditRequest,
    service: StudentService = Depends(get_student_service),
    user: User = Depends(get_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
) -> StudentProfileResponse:
    student = await service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    can_edit_nickname = await authorization.is_allowed(
        AuthorizationAction.EDIT_STUDENT_NICKNAME,
        user,
        student_id,
    )
    if not can_edit_nickname:
        raise HTTPException(status_code=403, detail="You cannot change this student's nickname")

    updated_student = await service.update_nickname(student_id, request.new_nickname)
    if updated_student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    return StudentProfileResponse.model_validate(updated_student)

@student_router.patch("/{student_id}/avatar-ring", response_model=StudentProfileResponse)
async def edit_student_avatar_ring(
    student_id: int,
    request: StudentAvatarEditRequest,
    service: StudentService = Depends(get_student_service),
    user: User = Depends(get_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
) -> StudentProfileResponse:
    student = await service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)

    can_edit_avatar_ring = await authorization.is_allowed(
        AuthorizationAction.EDIT_STUDENT_AVATAR, user, student_id
    )
    if not can_edit_avatar_ring:
        raise HTTPException(status_code=403, detail="You cannot change this student's avatar ring")

    updated_student = await service.update_student_avatar_ring(student_id, request.new_avatar)
    if updated_student is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.STUDENT_NOT_FOUND)
    return StudentProfileResponse.model_validate(updated_student)


@student_router.get("/{student_id}/credentials", response_model = StudentCredentialsResponse)
async def show_student_credentials(
    response: Response,
    student_id: int,
    _user: User = Depends(get_authenticated_teacher),
    student_service: StudentService = Depends(get_student_service),
    authorization: AuthorizationService = Depends(get_authorization_service)
) -> StudentCredentialsResponse:
    """Show student credentials for teacher (only if student in their group)"""
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    
    can_view_credentials = await authorization.is_allowed(
        AuthorizationAction.SHOW_STUDENT_CREDENTIALS,
        _user,
        student_id,
    )
    
    if not can_view_credentials:
        raise HTTPException(
            status_code=403,
            detail=HttpErrorMessage.ONLY_GROUP_STUDENT_TEACHER_CAN_DO
        )
        
    student = await student_service.get_student_by_id(student_id)
    if student is None:
        raise HTTPException(
            status_code=404,
            detail=HttpErrorMessage.STUDENT_NOT_FOUND,
        )
        
    return StudentCredentialsResponse(
        user_id = student.user_id,
        name = student.name,
        access_code= student.access_code
    )

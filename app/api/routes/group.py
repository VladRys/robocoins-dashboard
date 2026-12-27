from copy import error

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import (
    get_authenticated_admin,
    get_authenticated_teacher,
    get_authenticated_user,
    get_authorization_service,
    get_balance_service,
    get_group_service,
)
from app.api.errors import validation_error_message
from app.core.enums import AuthorizationAction, HttpErrorMessage
from app.models.group import Group
from app.models.user import User
from app.schemas.group import (
    GroupCreateRequest,
    GroupResponse,
    GroupStudentAssignmentRequest,
    GroupMonthlyGoalUpdateRequest,
    GroupMonthlyGoalUpdateResponse
)
from app.schemas.student import StudentProfileResponse
from app.schemas.balance import (
    BalanceTransactionResponse,
    GroupPracticeAwardResponse,
    GroupPracticeAwardStudent,
)
from app.services.balance import BalanceService
from app.schemas.teacher import TeacherAssignmentRequest
from app.services.group import GroupService
from app.services.authorization import AuthorizationService

group_router = APIRouter(
    prefix="/group",
    tags=["groups"],
)


def _group_response(group: Group) -> GroupResponse:
    return GroupResponse(
        id=group.id,
        name=group.name,
        course_id=group.course_id,
        group_monthly_goal=group.group_monthly_goal,
        students=[StudentProfileResponse.model_validate(student) for student in group.students],
        students_count=len(group.students),
        teacher_ids=[
            teacher_id
            for teacher_id in (group.teacher_1_id, group.teacher_2_id)
            if teacher_id is not None
        ],
    )


@group_router.post("/create", response_model=GroupResponse)
async def create_group(
    group: GroupCreateRequest,
    service: GroupService = Depends(get_group_service),
    _user = Depends(get_authenticated_admin),
) -> GroupResponse:
    try:
        new_group = await service.create_group(group)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(
                error,
                HttpErrorMessage.INVALID_TEACHER_ASSIGNMENT,
            ),
        ) from error

    if new_group is None:
        raise HTTPException(status_code=500, detail=HttpErrorMessage.FAILED_TO_CREATE_GROUP)

    return _group_response(new_group)


@group_router.get("/id/{group_id}", response_model=GroupResponse)
async def get_group_by_id(
    group_id: int,
    service: GroupService = Depends(get_group_service),
    _user = Depends(get_authenticated_user),
) -> GroupResponse:
    group = await service.get_group_by_id(group_id)

    if group is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)

    return _group_response(group)


@group_router.post(
    "/id/{group_id}/practice-completed",
    response_model=GroupPracticeAwardResponse,
)
async def award_group_practice_completed(
    group_id: int,
    service: BalanceService = Depends(get_balance_service),
    _user=Depends(get_authenticated_teacher),
) -> GroupPracticeAwardResponse:
    result = await service.award_group_practice_completed(group_id)
    if result is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)

    group, awards = result
    return GroupPracticeAwardResponse(
        group_id=group.id,
        affected_students=len(awards),
        students=[
            GroupPracticeAwardStudent(
                student_id=transaction.student_id,
                balance=balance,
                transaction=BalanceTransactionResponse.model_validate(transaction),
            )
            for balance, transaction in awards
        ],
    )


@group_router.get("/name/{name}", response_model=GroupResponse)
async def get_group_by_name(
    name: str,
    service: GroupService = Depends(get_group_service),
    _user = Depends(get_authenticated_user),
) -> GroupResponse:
    group = await service.get_group_by_name(name)

    if group is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)

    return _group_response(group)


@group_router.get("/course/{course_id}", response_model=list[GroupResponse])
async def get_groups_by_course_id(
    course_id: int,
    service: GroupService = Depends(get_group_service),
) -> list[GroupResponse]:
    groups = await service.get_groups_by_course_id(course_id)

    return [
        _group_response(group)
        for group in groups
    ]


@group_router.put("/id/{group_id}/teachers", response_model=GroupResponse)
async def assign_group_teachers(
    group_id: int,
    request: TeacherAssignmentRequest,
    service: GroupService = Depends(get_group_service),
    _user = Depends(get_authenticated_admin),
) -> GroupResponse: 
    try:
        group = await service.assign_group_teachers(group_id, request.teacher_ids)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(
                error,
                HttpErrorMessage.INVALID_TEACHER_ASSIGNMENT,
            ),
        ) from error

    if group is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)

    return _group_response(group)


@group_router.put("/id/{group_id}/student", response_model=GroupResponse)
async def assign_group_student(
    group_id: int,
    request: GroupStudentAssignmentRequest,
    service: GroupService = Depends(get_group_service),
    user: User = Depends(get_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
) -> GroupResponse:
    if not await authorization.is_allowed(
        AuthorizationAction.ASSIGN_STUDENT_TO_GROUP,
        user,
        group_id,
    ):
        raise HTTPException(status_code=403, detail="You cannot assign students to this group")

    try:
        group = await service.assign_group_student(group_id, request.student_id)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(error, HttpErrorMessage.STUDENT_NOT_FOUND),
        ) from error

    if group is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)
    return _group_response(group)


@group_router.delete("/id/{group_id}/student/{student_id}", response_model=GroupResponse)
async def remove_group_student(
    group_id: int,
    student_id: int,
    service: GroupService = Depends(get_group_service),
    user: User = Depends(get_authenticated_user),
    authorization: AuthorizationService = Depends(get_authorization_service),
) -> GroupResponse:
    if not await authorization.is_allowed(
        AuthorizationAction.REMOVE_STUDENT_FROM_GROUP,
        user,
        group_id,
    ):
        raise HTTPException(status_code=403, detail="You cannot remove students from this group")

    try:
        group = await service.remove_group_student(group_id, student_id)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(error, HttpErrorMessage.STUDENT_NOT_FOUND),
        ) from error

    if group is None:
        raise HTTPException(status_code=404, detail=HttpErrorMessage.GROUP_NOT_FOUND)
    return _group_response(group)

@group_router.patch(
    "/id/{group_id}/monthly-goal",
    response_model=GroupMonthlyGoalUpdateResponse,
)
async def update_group_monthly_goal(
    group_id: int,
    request: GroupMonthlyGoalUpdateRequest,
    service: GroupService = Depends(get_group_service),
    user: User = Depends(get_authenticated_teacher),
    authorization: AuthorizationService = Depends(get_authorization_service),
):
    if not await authorization.is_allowed(
        AuthorizationAction.UPDATE_GROUP_MONTHLY_GOAL,
        user,
        group_id,
    ):
        raise HTTPException(status_code=403, detail="You cannot update this group's monthly goal")

    try:
        if request.monthly_goal is None:
            monthly_goal = await service.generate_group_monthly_goal(group_id)
        else:
            monthly_goal_group = await service.update_group_monthly_goal(
                group_id,
                request.monthly_goal,
            )
            if monthly_goal_group is None:
                raise HTTPException(
                    status_code=404,
                    detail=HttpErrorMessage.GROUP_NOT_FOUND,
                )
            monthly_goal = monthly_goal_group.group_monthly_goal

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=validation_error_message(error, HttpErrorMessage.GROUP_NOT_FOUND),
        ) from error

    return GroupMonthlyGoalUpdateResponse(
        group_id=group_id,
        monthly_goal=monthly_goal,
    )

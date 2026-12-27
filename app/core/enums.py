from enum import Enum, StrEnum


class HttpErrorMessage(str, Enum):
    NOT_AUTHENTICATED = "Not authenticated"
    INVALID_SESSION_TOKEN = "Invalid session token"
    INVALID_SESSION = "Invalid session"
    SESSION_EXPIRED = "Session expired"
    USER_NOT_FOUND = "User not found"
    WRONG_ACCESS_CODE = "Wrong access code"
    STUDENT_PROFILE_NOT_FOUND = "Student profile not found"
    STUDENT_NOT_FOUND = "Student not found"
    TEACHER_NOT_FOUND = "Teacher not found"
    TEACHER_PROFILE_NOT_FOUND = "Teacher profile not found"
    GROUP_NOT_FOUND = "Group not found"
    FAILED_TO_CREATE_TEACHER = "Failed to create teacher"
    ONLY_STUDENTS_CAN_VIEW_CREDENTIALS = "Only students can view their credentials"
    ONLY_GROUP_STUDENT_TEACHER_CAN_DO = "Only student's teacher can do this." 
    TRANSACTION_NOT_FOUND = "Transaction not found"
    TRANSACTION_ALREADY_CANCELLED = "Transaction has already been cancelled"
    INSUFFICIENT_BALANCE_TO_CANCEL_TRANSACTION = "Insufficient balance to cancel this transaction"
    FAILED_TO_CREATE_GROUP = "Failed to create group"
    FAILED_TO_CREATE_STUDENT = "Failed to create student"
    FAILED_TO_CREATE_REWARD = "Failed to create reward"
    UNSUPPORTED_USER_ROLE = "Unsupported user role"
    ONLY_TEACHERS_CAN_MODIFY = "Only teachers can modify this resource"
    GROUPS_NOT_FOUND = "One or more groups were not found"
    GROUP_HAS_TOO_MANY_TEACHERS = "A group can have at most two teachers"
    DUPLICATE_TEACHER_IDS = "Teacher IDs must be unique"
    TEACHERS_NOT_FOUND = "One or more teachers were not found"
    INVALID_TEACHER_ASSIGNMENT = "Invalid teacher assignment"
    COURSE_ALREADY_EXISTS = "A course with this name already exists"
    COURSE_CREATION_FAILED = "Course creation failed"
    SOMETHING_WENT_WRONG = "Something went wrong"
    FORBIDDEN = "Forbidden"
    REWARD_NOT_FOUND = "Reward not found"
    CHANGE_STUDENT_GOAL = "Only student's teacher or admin can change student's goal"
    OPEN_REGISTRATION_DISABLED = "Open registration is disabled. Please contact a teacher to create an account."


class StatusEnum(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    
class ProductMode(StrEnum):
    DEV = "DEV"
    PROD = "PROD"


class UserRole(StrEnum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class GoogleOAuthFlow(StrEnum):
    LOGIN = "login"
    LINK = "link"


class GoogleOAuthStatus(StrEnum):
    LOGIN = "login"
    LINKED = "linked"
    NOT_LINKED = "not_linked"
    ALREADY_LINKED = "already_linked"
    SESSION_EXPIRED = "session_expired"
    INVALID_STATE = "invalid_state"
    CANCELLED = "cancelled"
    VERIFICATION_FAILED = "verification_failed"
    PROFILE_MISSING = "profile_missing"


class AuthorizationAction(StrEnum):
    ADMINISTRATOR_OPERATION = "administrator_operation"
    TEACHER_OPERATION = "teacher_operation"
    VIEW_STUDENT_CREDENTIALS = "view_student_credentials"
    ACCESS_DAILY_TASK = "access_daily_task"
    EDIT_STUDENT_AVATAR = "edit_student_avatar"
    EDIT_STUDENT_NICKNAME = "edit_student_nickname"
    ASSIGN_STUDENT_TO_GROUP = "assign_student_to_group"
    REMOVE_STUDENT_FROM_GROUP = "remove_student_from_group"
    SHOW_STUDENT_CREDENTIALS = "show_student_credentials"
    TEACHER_AND_ADMIN_OPERATION = "teacher_and_admin_operation"
    CHANGE_STUDENT_GOAL = "change_student_goal"
    VIEW_STUDENT_ACHIEVEMENTS_PROGRESS = "view_student_achievements_progress"
    ACTIVATE_REWARD = "activate_reward"
    UPDATE_GROUP_MONTHLY_GOAL = "update_group_monthly_goal"

class CourseCategory(StrEnum):
    EMBEDDED = "embedded"
    GAME_DEV = "game dev"
    WEB = "web"
    PRIMARY = "primary"
    PYTHON = "python"
    NO_CATEGORY = "no category"


class RewardType(StrEnum):
    PRIVILEGE = "privilege"
    REWARD = "reward"

class BalanceChangeType(StrEnum):
    PUNISH = "punish"
    REWARD = "reward"


class BalanceChangeReasons(StrEnum):
    THEORY = "theory"
    PRACTICE_COMPLETED = "practice_completed"
    ADDITIONAL_TASK_COMPLETED = "additional_task_completed"
    DISCIPLINE_BREAKDOWN = "discipline_breakdown"
    MIDDLE_LEVEL_VIOLATION = "middle_level_violation"
    SERIOUS_VIOLATION = "serious_violation"
    REWARD_PURCHASE = "reward_purchase"

    @property
    def type(self) -> BalanceChangeType:
        return {
            BalanceChangeReasons.THEORY: BalanceChangeType.REWARD,
            BalanceChangeReasons.PRACTICE_COMPLETED: BalanceChangeType.REWARD,
            BalanceChangeReasons.ADDITIONAL_TASK_COMPLETED: BalanceChangeType.REWARD,
            BalanceChangeReasons.DISCIPLINE_BREAKDOWN: BalanceChangeType.PUNISH,
            BalanceChangeReasons.MIDDLE_LEVEL_VIOLATION: BalanceChangeType.PUNISH,
            BalanceChangeReasons.SERIOUS_VIOLATION: BalanceChangeType.PUNISH,
        }[self]

    @property
    def balance_delta(self) -> float:
        return {
            BalanceChangeReasons.THEORY: 1.0,
            BalanceChangeReasons.PRACTICE_COMPLETED: 1.0,
            BalanceChangeReasons.ADDITIONAL_TASK_COMPLETED: 1.0,
            BalanceChangeReasons.DISCIPLINE_BREAKDOWN: -1.0,
            BalanceChangeReasons.MIDDLE_LEVEL_VIOLATION: -2.0,
            BalanceChangeReasons.SERIOUS_VIOLATION: -3.0,
            BalanceChangeReasons.REWARD_PURCHASE: 0.0,
        }[self]

class TaskType(StrEnum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    TEXT = "text"
    PICTURE = "picture"

class AchievementType(StrEnum):
    BADGE = "badge"
    TROPHY = "trophy"
    CERTIFICATE = "certificate"

class AchievementCategory(StrEnum):
    COINS_EARNING = "coins_earning"
    DAILY_TASK_STREAK = "daily_task_streak"
    DAILY_TASK_COMPLETION = "daily_task_completion"

class PurchasedRewardStatus(StrEnum):
    PURCHASED = "purchased"
    WAITING_FOR_ACTIVATION = "waiting_for_activation"
    ACTIVATED = "activated"
    EXPIRED = "expired"

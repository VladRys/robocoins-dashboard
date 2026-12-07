from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.api.dependencies import get_authenticated_admin, get_registration_service
from app.models.user import User
from app.services.registration import RegistrationService


registration_router = APIRouter(prefix="/admin/settings", tags=["admin settings"])


class RegistrationSettingRequest(BaseModel):
    open: bool


class RegistrationSettingResponse(BaseModel):
    open: bool


@registration_router.get("/open-registration", response_model=RegistrationSettingResponse)
async def get_open_registration(
    _admin: User = Depends(get_authenticated_admin),
    service: RegistrationService = Depends(get_registration_service),
) -> RegistrationSettingResponse:
    return RegistrationSettingResponse(open=await service.is_open())


@registration_router.put("/open-registration", response_model=RegistrationSettingResponse)
async def update_open_registration(
    request: RegistrationSettingRequest,
    _admin: User = Depends(get_authenticated_admin),
    service: RegistrationService = Depends(get_registration_service),
) -> RegistrationSettingResponse:
    current_value = await service.set_open(request.open)
    return RegistrationSettingResponse(open=current_value)

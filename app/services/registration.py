from app.core.config import Config as cfg
from app.repositories.app_setting import AppSettingRepository


REGISTRATION_SETTING_KEY = "open_registration"


class RegistrationService:
    def __init__(self, repository: AppSettingRepository):
        self.repository = repository

    async def is_open(self) -> bool:
        setting = await self.repository.get(REGISTRATION_SETTING_KEY)
        if setting is None:
            return cfg.OPEN_REGISTRATION
        return setting.value

    async def set_open(self, is_open: bool) -> bool:
        setting = await self.repository.set(REGISTRATION_SETTING_KEY, is_open)
        return setting.value

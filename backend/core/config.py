"""환경 설정. 환경 변수는 이 파일과 core/settings/에서만 읽는다.

설정 값은 사람별 파일(core/settings/)에 두고, 여기서는 모으기만 한다. 새 값은 자기 파일에 추가한다.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import SettingsConfigDict

from core.settings.admin import AdminSettings
from core.settings.common import CommonSettings
from core.settings.db import DbSettings
from core.settings.input import InputSettings


class Settings(CommonSettings, InputSettings, AdminSettings, DbSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

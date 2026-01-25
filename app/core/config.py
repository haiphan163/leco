from functools import lru_cache
from typing import Dict, Type

from app.core.settings.app import AppSettings
from app.core.settings.base import AppEnvTypes, BaseAppSettings
from app.core.settings.development import DevelopmentSettings
from app.core.settings.production import ProdAppSettings

environment: Dict[AppEnvTypes, Type[AppSettings]] = {
    AppEnvTypes.PRODUCTION: ProdAppSettings,
    AppEnvTypes.DEVELOPMENT: DevelopmentSettings,
}


@lru_cache
def get_app_settings() -> AppSettings:
    app_env = BaseAppSettings().app_env
    config = environment[app_env]
    return config()

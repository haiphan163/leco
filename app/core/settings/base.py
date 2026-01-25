from enum import Enum

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class AppEnvTypes(Enum):
    PRODUCTION = "PRODUCTION"
    DEVELOPMENT = "DEVELOPMENT"
    TESTING = "TESTING"


class BaseAppSettings(BaseSettings):
    app_env: AppEnvTypes = AppEnvTypes.DEVELOPMENT

    model_config = ConfigDict(
        env_file=".env",
        extra="ignore"
    )

import logging

from pydantic import ConfigDict

from app.core.settings.app import AppSettings


class DevelopmentSettings(AppSettings):
    debug: bool = False
    title: str = "Leco development space"
    logging_level: int = logging.DEBUG

    model_config = ConfigDict(env_file=".env", validate_assignment=True)

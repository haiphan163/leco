from pydantic import ConfigDict

from app.core.settings.app import AppSettings


class ProdAppSettings(AppSettings):
    model_config = ConfigDict(env_file="prod.env", validate_assignment=True)

import logging
from typing import List, Dict, Any

from pydantic import PostgresDsn, SecretStr, ConfigDict, RedisDsn
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    debug: bool = True
    docs_url: str = "/docs"
    openapi_prefix: str = ""
    openapi_url: str = "/openapi.json"
    redoc_url: str = "/redoc"
    title: str = "leco"
    version: str = "0.1.0"
    pool_size: int = 10

    database_url: PostgresDsn
    redis_url: RedisDsn

    max_connection_count: int = 10
    min_connection_count: int = 10

    secret_key: SecretStr
    api_prefix: str = "/api"
    judge0_url: str = "http://localhost:2358"

    jwt_token_prefix: str = "Token"

    allowed_hosts: List[str] = ["*"]

    logging_level: int = logging.INFO

    model_config = ConfigDict(validate_assignment=True)

    @property
    def fastapi_kwargs(self) -> Dict[str, Any]:
        return {
            "debug": self.debug,
            "docs_url": self.docs_url,
            "openapi_prefix": self.openapi_prefix,
            "openapi_url": self.openapi_url,
            "redoc_url": self.redoc_url,
            "title": self.title,
            "version": self.version,
        }

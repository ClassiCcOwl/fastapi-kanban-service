from pydantic import EmailStr, Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Team Task Board"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    APP_BASE_URL: str = "http://localhost:8000"

    # Database
    DATABASE_URL: str = Field(..., validation_alias="DATABASE_URL")

    # Redis
    REDIS_URL: str = Field(..., validation_alias="REDIS_URL")

    # JWT
    JWT_SECRET_KEY: str = Field(..., validation_alias="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        ..., validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        ..., validation_alias="REFRESH_TOKEN_EXPIRE_DAYS"
    )

    # FastMail
    MAIL_USERNAME: str = Field(..., validation_alias="MAIL_USERNAME")
    MAIL_PASSWORD: SecretStr = Field(..., validation_alias="MAIL_PASSWORD")
    MAIL_FROM: EmailStr = Field(..., validation_alias="MAIL_FROM")
    MAIL_PORT: int = Field(..., validation_alias="MAIL_PORT")
    MAIL_SERVER: str = Field(..., validation_alias="MAIL_SERVER")
    MAIL_FROM_NAME: str = Field(..., validation_alias="MAIL_FROM_NAME")
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True

    # Celery
    CELERY_BROKER_URL: str = Field(
        ..., validation_alias="CELERY_BROKER_URL"
    )  # Redis URL
    CELERY_RESULT_BACKEND: str = Field(..., validation_alias="CELERY_RESULT_BACKEND")

    # Rate Limiting
    RATE_LIMIT_AUTH: str = "5/minute"
    RATE_LIMIT_DEFAULT: str = "100/minute"

    # WebSocket
    WS_MAX_CONNECTIONS_PER_BOARD: int = 100

    model_config = {
        "populate_by_name": True,
        "case_sensitive": False,
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()

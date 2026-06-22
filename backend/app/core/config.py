from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    DATABASE_URL: str = os.environ.get(
        "DATABASE_URL",
        "sqlite:///./brewery.db"
    )
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    BCRYPT_ROUNDS: int = 12
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024
    ALLOWED_IMAGE_TYPES: list = ["image/jpeg", "image/png"]
    LOGIN_RATE_LIMIT: str = "5/minute"
    GENERAL_RATE_LIMIT: str = "100/minute"
    LOGIN_FAIL_THRESHOLD: int = 5
    LOGIN_FAIL_WINDOW: int = 300
    LOGIN_LOCKOUT_DURATION: int = 900

    class Config:
        env_file = ".env"


settings = Settings()

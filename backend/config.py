from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    nai_api_token: str = ""
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    admin_username: str = "admin"
    admin_password: str = "admin"
    admin2_username: str = ""
    admin2_password: str = ""
    database_url: str = "sqlite+aiosqlite:///data/nai_site.db"
    default_daily_quota: int = 30

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()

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
    default_vip_v5_daily_quota: int = 10
    default_vip_v5_weekly_quota: int = 50
    global_v5_weekly_limit: int = 0
    cors_origins: str = ""
    log_prompts: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def parsed_cors_origins(self) -> list[str]:
        if not self.cors_origins:
            return []
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

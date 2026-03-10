from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Vinted Mini CRM"
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./crm.db"
    telegram_bot_token: str = "8637423406:AAGA_M-1xmOSEu621viWw9fTzzUdSwUABVc"
    admin_telegram_ids: list[int] = []

    class Config:
        env_file = ".env"


settings = Settings()


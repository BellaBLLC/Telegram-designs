import os
from typing import List, Set
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    BOT_TOKEN: str = Field(default="", description="Telegram Bot API Token")
    ADMIN_IDS_RAW: str = Field(default="", validation_alias="ADMIN_IDS")
    BOT_USERNAME: str = Field(default="", description="Bot Username (without @)")
    DATABASE_PATH: str = Field(default="data/bot.db")
    TEMP_DIR: str = Field(default="/tmp/telegram_bot_temp")
    LOG_LEVEL: str = Field(default="INFO")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def admin_ids(self) -> Set[int]:
        if not self.ADMIN_IDS_RAW:
            return set()
        ids = set()
        for item in self.ADMIN_IDS_RAW.split(","):
            item = item.strip()
            if item.isdigit():
                ids.add(int(item))
        return ids

settings = Settings()

os.makedirs(os.path.dirname(settings.DATABASE_PATH) or "data", exist_ok=True)
os.makedirs(settings.TEMP_DIR, exist_ok=True)

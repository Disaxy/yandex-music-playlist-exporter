import shutil
from functools import lru_cache
from pathlib import Path

from dotenv import set_key
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(".env")
ENV_EXAMPLE_FILE = Path(".env.example")
DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///playlist.sqlite3"


class YandexSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    music_token: str | None = Field(default=None, alias="YANDEX_MUSIC_TOKEN")
    playlist_url: str | None = Field(default=None, alias="PLAYLIST_URL")


class OutputSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    output_file: str = Field(default="tracks.txt", alias="OUTPUT_FILE")


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    url: str = Field(default=DEFAULT_DATABASE_URL, alias="DATABASE_URL")


class Settings(BaseModel):
    yandex: YandexSettings = Field(default_factory=YandexSettings)
    output: OutputSettings = Field(default_factory=OutputSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def save_env_value(key: str, value: str) -> None:
    if not ENV_FILE.exists():
        ENV_FILE.touch()

    set_key(ENV_FILE, key, value)


def create_env_file(force: bool = False) -> bool:
    if ENV_FILE.exists() and not force:
        return False

    if not ENV_EXAMPLE_FILE.exists():
        msg = "Не найден .env.example"
        raise FileNotFoundError(msg)

    shutil.copyfile(ENV_EXAMPLE_FILE, ENV_FILE)
    return True

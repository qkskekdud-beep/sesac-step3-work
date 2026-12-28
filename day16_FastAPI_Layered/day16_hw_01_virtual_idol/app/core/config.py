from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = PROJECT_DIR / "idol.db"
PROFILES_DIR = DATA_DIR / "profiles"
PHOTOS_DIR = PROJECT_DIR / "photos"
SEOUL = ZoneInfo("Asia/Seoul")


def find_env_file() -> Path | None:
    folders = (PROJECT_DIR, *PROJECT_DIR.parents)
    for folder in folders:
        if (folder / "업데이트.py").is_file() and (folder / ".env").is_file():
            return folder / ".env"
    return next(
        (folder / ".env" for folder in folders if (folder / ".env").is_file()),
        None,
    )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    upstage_api_key: SecretStr | None = None
    answer_model: str = "solar-mini-4-5"
    model_call_limit: int = 4

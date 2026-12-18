"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv(".env")


@dataclass(frozen=True)
class Settings:
    """Runtime settings for the application and database."""

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./sagent.db")


settings = Settings()

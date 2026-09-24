"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
	"""Runtime settings for the application and database."""

	database_url: str = os.getenv("DATABASE_URL", "sqlite:///./sagent.db")
	sql_echo: bool = os.getenv("SQL_ECHO", "false").lower() == "true"


settings = Settings()

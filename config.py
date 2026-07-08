from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_APP_NAME = "LeetCode Contest Backend"
DEFAULT_VERSION = "1.0.0"
DEFAULT_BASE_URL = "https://leetcode.com"
DEFAULT_CACHE_FILE = ROOT_DIR / "cache" / "contest_cache.json"
DEFAULT_CACHE_TTL_SECONDS = 900
DEFAULT_REQUEST_TIMEOUT_SECONDS = 15
DEFAULT_RETRY_ATTEMPTS = 3
DEFAULT_RETRY_BASE_DELAY_SECONDS = 0.5
DEFAULT_MAX_CONTEST_NUMBERS = 2000
DEFAULT_CORS_ORIGINS = ("*",)
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


@dataclass(frozen=True, slots=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str = DEFAULT_APP_NAME
    version: str = DEFAULT_VERSION
    base_url: str = DEFAULT_BASE_URL
    cache_file: Path = DEFAULT_CACHE_FILE
    cache_ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS
    request_timeout_seconds: int = DEFAULT_REQUEST_TIMEOUT_SECONDS
    retry_attempts: int = DEFAULT_RETRY_ATTEMPTS
    retry_base_delay_seconds: float = DEFAULT_RETRY_BASE_DELAY_SECONDS
    max_contest_numbers: int = DEFAULT_MAX_CONTEST_NUMBERS
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS
    user_agent: str = DEFAULT_USER_AGENT

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from environment values."""

        cache_file = Path(os.getenv("CACHE_FILE", str(DEFAULT_CACHE_FILE)))
        cache_ttl_seconds = int(os.getenv("CACHE_TTL_SECONDS", str(DEFAULT_CACHE_TTL_SECONDS)))
        request_timeout_seconds = int(
            os.getenv("REQUEST_TIMEOUT_SECONDS", str(DEFAULT_REQUEST_TIMEOUT_SECONDS))
        )
        retry_attempts = int(os.getenv("RETRY_ATTEMPTS", str(DEFAULT_RETRY_ATTEMPTS)))
        retry_base_delay_seconds = float(
            os.getenv("RETRY_BASE_DELAY_SECONDS", str(DEFAULT_RETRY_BASE_DELAY_SECONDS))
        )
        max_contest_numbers = int(os.getenv("MAX_CONTEST_NUMBERS", str(DEFAULT_MAX_CONTEST_NUMBERS)))
        cors_origins_raw = os.getenv("CORS_ORIGINS", "*")
        cors_origins = tuple(
            origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()
        ) or ("*",)

        return cls(
            cache_file=cache_file,
            cache_ttl_seconds=cache_ttl_seconds,
            request_timeout_seconds=request_timeout_seconds,
            retry_attempts=retry_attempts,
            retry_base_delay_seconds=retry_base_delay_seconds,
            max_contest_numbers=max_contest_numbers,
            cors_origins=cors_origins,
        )


settings = Settings.from_env()

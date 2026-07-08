from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from models import ContestType

CONTEST_SLUG_PATTERN = re.compile(r"^(weekly|biweekly)-contest-(\d+)$")


class BackendError(Exception):
    """Base class for backend exceptions."""


class ContestNotFoundError(BackendError):
    """Raised when a contest cannot be located."""


class InvalidContestSlugError(BackendError):
    """Raised when a contest slug is malformed."""


class LeetCodeRequestError(BackendError):
    """Raised when a request to LeetCode fails after retries."""


def utc_timestamp() -> int:
    """Return the current Unix timestamp in UTC."""

    return int(time.time())


def build_contest_slug(contest_type: ContestType, number: int) -> str:
    """Build the canonical LeetCode contest slug."""

    return f"{contest_type}-contest-{number}"


def parse_contest_slug(slug: str) -> tuple[ContestType, int] | None:
    """Parse a contest slug into type and contest number."""

    match = CONTEST_SLUG_PATTERN.fullmatch(slug.strip())
    if not match:
        return None
    contest_type = match.group(1)
    return contest_type, int(match.group(2))


def ensure_parent_dir(path: Path) -> None:
    """Create the parent directory for a path if needed."""

    path.parent.mkdir(parents=True, exist_ok=True)


def load_json_file(path: Path, default: Any) -> Any:
    """Load JSON from disk and return a default value on errors."""

    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def write_json_file(path: Path, data: Any) -> None:
    """Persist JSON to disk with a stable format."""

    ensure_parent_dir(path)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_logger(name: str = "leetcode_backend") -> logging.Logger:
    """Create or reuse the application logger."""

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s - %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger

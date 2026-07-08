from __future__ import annotations

from config import Settings
from contest_fetcher import ContestFetcher
from models import ContestType
from utils import ContestNotFoundError, build_logger


class ContestDetector:
    """Detect the latest completed contest with minimal network usage."""

    def __init__(self, fetcher: ContestFetcher, settings: Settings, logger=None) -> None:
        self.fetcher = fetcher
        self.settings = settings
        self.logger = logger or build_logger(__name__)

    def latest_completed_number(
        self,
        contest_type: ContestType,
        cached_number: int | None = None,
    ) -> int:
        """Return the latest completed contest number."""

        if cached_number is not None:
            candidate = cached_number + 1
            if self.fetcher.contest_exists(contest_type, candidate):
                self.logger.info("Contest detected: %s #%s", contest_type, candidate)
                return candidate
            if self.fetcher.contest_exists(contest_type, cached_number):
                self.logger.info("Contest detected: %s #%s", contest_type, cached_number)
                return cached_number

        latest = self.fetcher.get_latest_contest_summary(contest_type)
        self.logger.info("Contest detected: %s #%s", contest_type, latest.number)
        return latest.number

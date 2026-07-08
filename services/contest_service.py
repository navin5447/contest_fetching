from __future__ import annotations

from dataclasses import dataclass

from cache import ContestCache
from config import Settings
from contest_detector import ContestDetector
from contest_fetcher import ContestFetcher
from models import ContestResponse, ContestType
from utils import (
    BackendError,
    ContestNotFoundError,
    InvalidContestSlugError,
    build_logger,
    parse_contest_slug,
    utc_timestamp,
)


@dataclass(slots=True)
class ContestService:
    """Coordinate caching, detection, and fetches for contest metadata."""

    settings: Settings
    cache: ContestCache
    detector: ContestDetector
    fetcher: ContestFetcher
    logger: object

    @classmethod
    def create(cls, settings: Settings) -> "ContestService":
        """Build a fully wired service instance."""

        logger = build_logger(__name__)
        fetcher = ContestFetcher(settings=settings, logger=logger)
        detector = ContestDetector(fetcher=fetcher, settings=settings, logger=logger)
        cache = ContestCache(settings.cache_file)
        return cls(settings=settings, cache=cache, detector=detector, fetcher=fetcher, logger=logger)

    def get_contest_by_type(self, contest_type: ContestType) -> ContestResponse:
        """Return the latest completed contest for one contest family."""

        cached_entry = self.cache.get_entry(contest_type)
        if cached_entry is None or not self._is_contest_valid(cached_entry.data):
            self.logger.info("Cache miss for %s", contest_type)
            latest_summary = self.fetcher.get_latest_contest_summary(contest_type)
            contest = self.fetcher.fetch_contest_by_slug(latest_summary.slug)
            self.cache.update_entry(contest_type, latest_summary.number, contest)
            return contest

        latest_summary = self.fetcher.get_latest_contest_summary(contest_type)

        if cached_entry.slug == latest_summary.slug:
            self.logger.info("Cache hit for %s", contest_type)
            return cached_entry.data

        if cached_entry.number + 1 == latest_summary.number:
            self.logger.info("Cache miss for %s", contest_type)
            contest = self.fetcher.fetch_contest_by_slug(latest_summary.slug)
            self.cache.update_entry(contest_type, latest_summary.number, contest)
            return contest

        self.logger.info("Cache miss for %s", contest_type)
        contest = self.fetcher.fetch_contest_by_slug(latest_summary.slug)
        self.cache.update_entry(contest_type, latest_summary.number, contest)
        return contest

    def get_latest_contest(self) -> ContestResponse:
        """Return the most recently completed contest across both families."""

        weekly = self.get_contest_by_type("weekly")
        biweekly = self.get_contest_by_type("biweekly")
        latest = weekly if weekly.end_time >= biweekly.end_time else biweekly
        self.logger.info("Contest detected: latest=%s", latest.slug)
        return latest.model_copy(update={"type": None})

    def get_contest_by_slug(self, slug: str) -> ContestResponse:
        """Return metadata for an explicit contest slug."""

        parsed = parse_contest_slug(slug)
        if parsed is None:
            raise InvalidContestSlugError("Invalid contest slug")

        contest_type, number = parsed
        cached_entry = self.cache.get_entry(contest_type)
        if cached_entry is not None and cached_entry.slug == slug:
            self.logger.info("Cache hit for %s", slug)
            return cached_entry.data

        contest = self.fetcher.fetch_contest(contest_type, number)
        if contest.slug != slug:
            contest = contest.model_copy(update={"slug": slug})
        return contest

    @staticmethod
    def _is_contest_valid(contest: ContestResponse) -> bool:
        """Validate cached contest data before returning it."""

        return (
            contest.start_time is not None
            and contest.duration is not None
            and contest.end_time is not None
            and contest.start_time > 0
            and contest.duration > 0
            and contest.end_time > 0
            and len(contest.problems) > 0
        )

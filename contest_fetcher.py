from __future__ import annotations

import json
import re
import time
from typing import Any

import cloudscraper

from config import Settings
from models import ContestResponse, ContestSummary, ContestType
from utils import BackendError, ContestNotFoundError, LeetCodeRequestError, build_logger, parse_contest_slug, utc_timestamp

RETRYABLE_STATUSES = {403, 429, 500}

PAST_CONTESTS_QUERY = """
query pastContests($pageNo: Int, $numPerPage: Int) {
    pastContests(pageNo: $pageNo, numPerPage: $numPerPage) {
        pageNum
        currentPage
        totalNum
        numPerPage
        data {
            title
            titleSlug
            startTime
            originStartTime
            cardImg
            sponsors { name }
        }
    }
}
""".strip()

CONTEST_DETAIL_QUERY = """
query contestDetailPage($contestSlug: String!) {
    contestDetailPage(contestSlug: $contestSlug) {
        startTime
        duration
        titleSlug
        title
        titleCn
        description
        descriptionCn
        descriptionStyle
        discussUrl
        cardImg
        cardImgApp
        isVirtual
        isRegistered
        isRegisteredTwice
        registerUserNum
    }
}
""".strip()

CONTEST_QUESTION_LIST_QUERY = """
query contestQuestionList($contestSlug: String!) {
    contestQuestionList(contestSlug: $contestSlug) {
        isAc
        credit
        title
        titleSlug
        titleCn
        questionId
        isContest
    }
}
""".strip()


class ContestFetcher:
    """Fetch contest metadata and extract problem slugs from LeetCode."""

    def __init__(self, settings: Settings, logger=None, session=None) -> None:
        self.settings = settings
        self.logger = logger or build_logger(__name__)
        self.session = session or cloudscraper.create_scraper()

    def _request_json(self, url: str) -> dict[str, Any]:
        """Request JSON with retry/backoff handling."""

        delay = self.settings.retry_base_delay_seconds
        last_error: Exception | None = None

        for attempt in range(1, self.settings.retry_attempts + 1):
            try:
                response = self.session.get(
                    url,
                    timeout=self.settings.request_timeout_seconds,
                    headers={"User-Agent": self.settings.user_agent},
                )
                self.logger.info("HTTP Status: %s", response.status_code)
                if response.status_code in RETRYABLE_STATUSES:
                    self.logger.warning("Retry %s/%s for %s (status %s)", attempt, self.settings.retry_attempts, url, response.status_code)
                    self.logger.error("Cloudscraper exception: status %s", response.status_code)
                    self.logger.error("Response body: %s", response.text[:1000])
                    if attempt < self.settings.retry_attempts:
                        time.sleep(delay)
                        delay *= 2
                        continue
                    raise LeetCodeRequestError(
                        f"LeetCode returned status {response.status_code} for {url}"
                    )
                if response.status_code == 404:
                    raise ContestNotFoundError(f"Contest not found: {url}")
                response.raise_for_status()
                try:
                    payload = response.json()
                except ValueError:
                    payload = json.loads(response.text)
                if not isinstance(payload, dict):
                    raise LeetCodeRequestError(f"Unexpected JSON payload from {url}")
                return payload
            except ContestNotFoundError:
                raise
            except (Exception, LeetCodeRequestError, json.JSONDecodeError) as exc:
                last_error = exc
                self.logger.error("Cloudscraper exception: %s", exc.__class__.__name__, exc_info=True)
                if attempt >= self.settings.retry_attempts:
                    raise LeetCodeRequestError(f"Failed to fetch {url}") from exc
                self.logger.warning("Retry %s/%s for %s due to %s", attempt, self.settings.retry_attempts, url, exc.__class__.__name__)
                time.sleep(delay)
                delay *= 2

        raise LeetCodeRequestError(f"Failed to fetch {url}") from last_error

    def _graphql_request(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        """Execute a GraphQL request against LeetCode with retries."""

        url = f"{self.settings.base_url}/graphql/"
        delay = self.settings.retry_base_delay_seconds
        last_error: Exception | None = None

        for attempt in range(1, self.settings.retry_attempts + 1):
            try:
                response = self.session.post(
                    url,
                    json={"query": query, "variables": variables},
                    timeout=self.settings.request_timeout_seconds,
                    headers={"User-Agent": self.settings.user_agent},
                )
                self.logger.info("HTTP Status: %s", response.status_code)
                if response.status_code in RETRYABLE_STATUSES:
                    self.logger.warning("Retry %s/%s for %s (status %s)", attempt, self.settings.retry_attempts, url, response.status_code)
                    self.logger.error("Cloudscraper exception: status %s", response.status_code)
                    self.logger.error("Response body: %s", response.text[:1000])
                    if attempt < self.settings.retry_attempts:
                        time.sleep(delay)
                        delay *= 2
                        continue
                    raise LeetCodeRequestError(f"LeetCode returned status {response.status_code} for GraphQL")
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise LeetCodeRequestError("Unexpected GraphQL payload")
                if payload.get("errors"):
                    raise LeetCodeRequestError(json.dumps(payload["errors"]))
                data = payload.get("data")
                if not isinstance(data, dict):
                    raise LeetCodeRequestError("Missing GraphQL data")
                return data
            except Exception as exc:
                last_error = exc
                self.logger.error("Cloudscraper exception: %s", exc.__class__.__name__, exc_info=True)
                if attempt >= self.settings.retry_attempts:
                    raise LeetCodeRequestError("GraphQL request failed") from exc
                self.logger.warning("Retry %s/%s for %s due to %s", attempt, self.settings.retry_attempts, url, exc.__class__.__name__)
                time.sleep(delay)
                delay *= 2

        raise LeetCodeRequestError("GraphQL request failed") from last_error

    @staticmethod
    def _contest_number_from_slug(slug: str) -> int:
        """Extract the contest number from a contest slug."""

        parsed = parse_contest_slug(slug)
        if parsed is None:
            raise ContestNotFoundError(f"Contest not found: {slug}")
        return parsed[1]

    def extract_problem_slugs(self, questions: list[dict[str, Any]] | None) -> list[str]:
        """Extract title slugs from contest question objects."""

        problems: list[str] = []
        for question in questions or []:
            if not isinstance(question, dict):
                continue
            slug = (
                question.get("title_slug")
                or question.get("titleSlug")
                or question.get("slug")
            )
            if isinstance(slug, str) and slug.strip():
                problems.append(slug.strip())
        return problems

    def get_past_contests(self, page_no: int = 1, num_per_page: int = 10) -> list[dict[str, Any]]:
        """Fetch a page of past contests from LeetCode."""

        data = self._graphql_request(PAST_CONTESTS_QUERY, {"pageNo": page_no, "numPerPage": num_per_page})
        contest_page = data.get("pastContests")
        if not isinstance(contest_page, dict):
            raise LeetCodeRequestError("Missing pastContests data")
        contests = contest_page.get("data")
        if not isinstance(contests, list):
            raise LeetCodeRequestError("Missing pastContests list")
        self.logger.info("Contest detected page fetched: %s", page_no)
        return [item for item in contests if isinstance(item, dict)]

    def get_latest_contest_summary(self, contest_type: ContestType) -> ContestSummary:
        """Return the latest verified contest summary for a contest family."""

        return self.find_latest_verified_contest(contest_type)

    def find_latest_verified_contest(self, contest_type: ContestType) -> ContestSummary:
        """Search backwards through verified past contests until a valid contest is found."""

        page_no = 1
        while True:
            contests = self.get_past_contests(page_no=page_no, num_per_page=10)
            if not contests:
                break
            for contest in contests:
                slug = contest.get("titleSlug")
                title = contest.get("title")
                if not isinstance(slug, str) or not isinstance(title, str):
                    continue
                parsed = parse_contest_slug(slug)
                if parsed is None or parsed[0] != contest_type:
                    continue
                self.logger.info("Trying contest: %s", slug)
                response = self._fetch_and_validate_contest(contest_type, slug)
                self.logger.info("Contest title: %s", response.title)
                self.logger.info("Problem count: %s", len(response.problems))
                number = parsed[1]
                return ContestSummary(
                    type=contest_type,
                    number=number,
                    title=response.title,
                    slug=response.slug,
                    start_time=response.start_time,
                    duration=response.duration,
                )
            page_no += 1
        raise ContestNotFoundError(f"No verified {contest_type} contest found")

    def fetch_contest(self, contest_type: ContestType, number: int) -> ContestResponse:
        """Fetch contest metadata for a specific contest number."""

        slug = self._contest_slug(contest_type, number)
        return self._fetch_and_validate_contest(contest_type, slug)

    def fetch_contest_by_slug(self, slug: str) -> ContestResponse:
        """Fetch contest metadata from a contest slug."""

        parsed = parse_contest_slug(slug)
        if parsed is None:
            raise ContestNotFoundError(f"Contest not found: {slug}")
        contest_type, _ = parsed
        return self._fetch_and_validate_contest(contest_type, slug)

    def contest_exists(self, contest_type: ContestType, number: int) -> bool:
        """Return True when a contest exists and has already completed."""

        try:
            contest = self.fetch_contest(contest_type, number)
        except ContestNotFoundError:
            return False
        return contest.end_time <= utc_timestamp()

    def _fetch_and_validate_contest(self, contest_type: ContestType, slug: str) -> ContestResponse:
        """Fetch contest detail and questions, then validate the result."""

        self.logger.info("Trying contest: %s", slug)
        detail_data = self._graphql_request(CONTEST_DETAIL_QUERY, {"contestSlug": slug})
        detail = detail_data.get("contestDetailPage")
        if not isinstance(detail, dict):
            raise LeetCodeRequestError(f"Missing contest detail for {slug}")

        question_data = self._graphql_request(CONTEST_QUESTION_LIST_QUERY, {"contestSlug": slug})
        questions = question_data.get("contestQuestionList")
        if not isinstance(questions, list):
            raise LeetCodeRequestError(f"Missing contest questions for {slug}")

        problems = self.extract_problem_slugs(questions)
        if not problems:
            raise LeetCodeRequestError(f"No problems found for {slug}")

        title = self._require_string(detail.get("title"), f"Missing contest title for {slug}")
        actual_slug = self._require_string(detail.get("titleSlug"), f"Missing contest slug for {slug}")
        start_time = self._require_int(detail.get("startTime"), f"Missing contest start time for {slug}")
        duration = self._require_int(detail.get("duration"), f"Missing contest duration for {slug}")
        if start_time <= 0 or duration <= 0:
            raise LeetCodeRequestError(f"Invalid contest timing for {slug}")

        contest = ContestResponse(
            type=contest_type,
            title=title,
            slug=actual_slug,
            start_time=start_time,
            duration=duration,
            end_time=start_time + duration,
            problems=problems,
        )

        if contest.start_time is None or contest.duration is None or len(contest.problems) == 0:
            raise LeetCodeRequestError(f"Invalid contest payload for {slug}")

        self.logger.info("Contest fetched: %s", contest.slug)
        self.logger.info("Problems fetched: %s", contest.slug)
        return contest

    @staticmethod
    def _contest_slug(contest_type: ContestType, number: int) -> str:
        """Build a canonical contest slug."""

        return f"{contest_type}-contest-{number}"

    @staticmethod
    def _require_int(value: Any, error_message: str) -> int:
        """Convert a value to an integer or raise."""

        if value is None:
            raise LeetCodeRequestError(error_message)
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise LeetCodeRequestError(error_message) from exc

    @staticmethod
    def _require_string(value: Any, error_message: str) -> str:
        """Return a non-empty string or raise."""

        if not isinstance(value, str) or not value.strip():
            raise LeetCodeRequestError(error_message)
        return value.strip()

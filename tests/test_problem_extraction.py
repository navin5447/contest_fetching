from __future__ import annotations

from config import Settings
from contest_fetcher import ContestFetcher


class DummySession:
    def get(self, *args, **kwargs):  # pragma: no cover - not used in this test
        raise AssertionError("network should not be called")


def test_problem_extraction_handles_multiple_key_styles() -> None:
    fetcher = ContestFetcher(settings=Settings.from_env(), session=DummySession())

    problems = fetcher.extract_problem_slugs(
        [
            {"titleSlug": "problem-one"},
            {"title_slug": "problem-two"},
            {"slug": "problem-three"},
            {"titleSlug": "problem-one"},
        ]
    )

    assert problems == ["problem-one", "problem-two", "problem-three", "problem-one"]

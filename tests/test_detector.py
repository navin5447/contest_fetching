from __future__ import annotations

from contest_detector import ContestDetector
from config import Settings


class FakeFetcher:
    def __init__(self, completed_numbers: set[int], latest_number: int = 6) -> None:
        self.completed_numbers = completed_numbers
        self.latest_number = latest_number
        self.calls: list[tuple[str, int]] = []

    def contest_exists(self, contest_type: str, number: int) -> bool:
        self.calls.append((contest_type, number))
        return number in self.completed_numbers

    def get_latest_contest_summary(self, contest_type: str):
        self.calls.append((contest_type, self.latest_number))
        return type("Summary", (), {"number": self.latest_number})()


def test_detector_uses_verified_next_contest_when_available() -> None:
    fetcher = FakeFetcher({6, 7}, latest_number=7)
    detector = ContestDetector(fetcher=fetcher, settings=Settings.from_env())

    assert detector.latest_completed_number("weekly", cached_number=6) == 7


def test_detector_falls_back_to_verified_latest_when_cache_is_stale() -> None:
    fetcher = FakeFetcher({6}, latest_number=6)
    detector = ContestDetector(fetcher=fetcher, settings=Settings.from_env())

    assert detector.latest_completed_number("weekly", cached_number=4) == 6
    assert fetcher.calls[-1] == ("weekly", 6)

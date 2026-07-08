from __future__ import annotations

from cache import ContestCache
from models import ContestResponse


def test_cache_round_trip(tmp_path) -> None:
    cache_file = tmp_path / "contest_cache.json"
    cache = ContestCache(cache_file)

    contest = ContestResponse(
        type="weekly",
        title="Weekly Contest 480",
        slug="weekly-contest-480",
        start_time=1752300000,
        duration=5400,
        end_time=1752305400,
        problems=["problem-a", "problem-b"],
    )

    cache.update_entry("weekly", 480, contest)

    loaded = cache.get_entry("weekly")
    assert loaded is not None
    assert loaded.number == 480
    assert loaded.slug == "weekly-contest-480"
    assert loaded.data.title == "Weekly Contest 480"
    assert loaded.data.problems == ["problem-a", "problem-b"]

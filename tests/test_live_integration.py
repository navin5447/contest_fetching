from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app import app


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_CONTEST_TESTS") != "1",
    reason="Live LeetCode integration test disabled",
)


def test_live_latest_contest_endpoint_returns_real_data() -> None:
    client = TestClient(app)
    response = client.get("/contest/latest")

    assert response.status_code == 200
    payload = response.json()
    assert payload["title"]
    assert payload["slug"].startswith(("weekly-contest-", "biweekly-contest-"))
    assert payload["start_time"] > 0
    assert payload["duration"] > 0
    assert payload["end_time"] > 0
    assert len(payload["problems"]) == 4
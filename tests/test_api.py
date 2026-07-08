from __future__ import annotations

from fastapi.testclient import TestClient

from app import app
from models import ContestResponse
from utils import InvalidContestSlugError


class FakeService:
    def __init__(self) -> None:
        self.latest = ContestResponse(
            title="Weekly Contest 480",
            slug="weekly-contest-480",
            start_time=1752300000,
            duration=5400,
            end_time=1752305400,
            problems=["problem-a", "problem-b"],
        )
        self.weekly = self.latest.model_copy(update={"type": "weekly"})
        self.biweekly = ContestResponse(
            type="biweekly",
            title="Biweekly Contest 148",
            slug="biweekly-contest-148",
            start_time=1751700000,
            duration=5400,
            end_time=1751705400,
            problems=["problem-c", "problem-d"],
        )

    def get_latest_contest(self) -> ContestResponse:
        return self.latest

    def get_contest_by_type(self, contest_type: str) -> ContestResponse:
        if contest_type == "weekly":
            return self.weekly
        return self.biweekly

    def get_contest_by_slug(self, slug: str) -> ContestResponse:
        if slug == self.latest.slug:
            return self.latest
        raise InvalidContestSlugError("Invalid contest slug")


client = TestClient(app)
app.state.contest_service = FakeService()


def test_root_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "LeetCode Contest Backend",
        "version": "1.0.0",
    }


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_latest_endpoint_returns_gas_payload_shape() -> None:
    response = client.get("/contest/latest")
    assert response.status_code == 200
    assert response.json() == {
        "title": "Weekly Contest 480",
        "slug": "weekly-contest-480",
        "start_time": 1752300000,
        "duration": 5400,
        "end_time": 1752305400,
        "problems": ["problem-a", "problem-b"],
    }


def test_specific_contest_slug_endpoint() -> None:
    response = client.get("/contest/weekly-contest-480")
    assert response.status_code == 200
    assert response.json()["slug"] == "weekly-contest-480"


def test_invalid_slug_returns_json_error() -> None:
    response = client.get("/contest/not-a-real-slug")
    assert response.status_code == 400
    assert response.json() == {"success": False, "message": "Invalid contest slug"}

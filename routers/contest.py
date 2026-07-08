from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from models import ContestResponse
from services.contest_service import ContestService

router = APIRouter(prefix="/contest", tags=["contest"])


def get_contest_service(request: Request) -> ContestService:
    """Resolve the shared contest service from app state."""

    return request.app.state.contest_service


@router.get("/latest", response_model=ContestResponse, response_model_exclude_none=True)
def latest_contest(service: ContestService = Depends(get_contest_service)) -> ContestResponse:
    """Return the latest completed contest across both contest families."""

    contest = service.get_latest_contest()
    return contest.model_copy(update={"type": None})


@router.get("/weekly", response_model=ContestResponse)
def latest_weekly(service: ContestService = Depends(get_contest_service)) -> ContestResponse:
    """Return the latest completed weekly contest."""

    return service.get_contest_by_type("weekly")


@router.get("/biweekly", response_model=ContestResponse)
def latest_biweekly(service: ContestService = Depends(get_contest_service)) -> ContestResponse:
    """Return the latest completed biweekly contest."""

    return service.get_contest_by_type("biweekly")


@router.get("/{slug}", response_model=ContestResponse)
def contest_by_slug(slug: str, service: ContestService = Depends(get_contest_service)) -> ContestResponse:
    """Return contest metadata for a specific slug."""

    return service.get_contest_by_slug(slug)

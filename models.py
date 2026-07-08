from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ContestType = Literal["weekly", "biweekly"]


class ContestResponse(BaseModel):
    """Validated contest metadata returned by the backend."""

    model_config = ConfigDict(extra="ignore")

    type: ContestType | None = None
    title: str
    slug: str
    start_time: int = Field(ge=0)
    duration: int = Field(ge=0)
    end_time: int = Field(ge=0)
    problems: list[str] = Field(default_factory=list)

    @field_validator("title", "slug")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("problems")
    @classmethod
    def _normalize_problems(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            slug = value.strip()
            if slug and slug not in cleaned:
                cleaned.append(slug)
        return cleaned


class ContestSummary(BaseModel):
    """Lightweight verified contest summary used for latest-contest discovery."""

    model_config = ConfigDict(extra="ignore")

    type: ContestType
    number: int = Field(ge=1)
    title: str
    slug: str
    start_time: int = Field(ge=0)
    duration: int = Field(ge=0)

    @field_validator("title", "slug")
    @classmethod
    def _strip_non_empty_summary(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy"] = "healthy"


class ErrorResponse(BaseModel):
    """Standard JSON error envelope."""

    success: bool = False
    message: str


class ContestCacheEntry(BaseModel):
    """Persistent cache entry for one contest type."""

    model_config = ConfigDict(extra="ignore")

    number: int = Field(ge=1)
    slug: str
    updated: int = Field(ge=0)
    data: ContestResponse


class ContestCacheDocument(BaseModel):
    """Complete cache document stored on disk."""

    model_config = ConfigDict(extra="ignore")

    weekly: ContestCacheEntry | None = None
    biweekly: ContestCacheEntry | None = None

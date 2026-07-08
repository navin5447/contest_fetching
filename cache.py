from __future__ import annotations

from pathlib import Path
from threading import RLock

from models import ContestCacheDocument, ContestCacheEntry, ContestResponse, ContestType
from utils import load_json_file, utc_timestamp, write_json_file


class ContestCache:
    """Persistent cache for weekly and biweekly contest metadata."""

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path
        self._lock = RLock()

    def load(self) -> ContestCacheDocument:
        """Load the cache document from disk."""

        with self._lock:
            raw = load_json_file(self.file_path, default={})
            if not isinstance(raw, dict):
                raw = {}
            return ContestCacheDocument.model_validate(raw)

    def save(self, document: ContestCacheDocument) -> None:
        """Write the cache document to disk."""

        with self._lock:
            write_json_file(self.file_path, document.model_dump(mode="json"))

    def get_entry(self, contest_type: ContestType) -> ContestCacheEntry | None:
        """Return the cached entry for a contest type, if any."""

        document = self.load()
        return getattr(document, contest_type)

    def update_entry(
        self,
        contest_type: ContestType,
        number: int,
        data: ContestResponse,
    ) -> ContestCacheEntry:
        """Persist a fresh contest entry and return the stored record."""

        document = self.load()
        entry = ContestCacheEntry(
            number=number,
            slug=data.slug,
            updated=utc_timestamp(),
            data=data,
        )
        setattr(document, contest_type, entry)
        self.save(document)
        return entry

    def touch_entry(self, contest_type: ContestType) -> ContestCacheEntry | None:
        """Update the timestamp for an existing cache entry."""

        document = self.load()
        entry = getattr(document, contest_type)
        if entry is None:
            return None
        entry.updated = utc_timestamp()
        setattr(document, contest_type, entry)
        self.save(document)
        return entry

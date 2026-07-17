from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from megajuggler.paths import sources_lock_path


class LibraryOfJugglingLock(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    repository: HttpUrl
    commit: str
    source_archive_sha256: str = Field(alias="sourceArchiveSha256")
    media_archive_url: HttpUrl = Field(alias="mediaArchiveUrl")
    media_archive_sha256: str = Field(alias="mediaArchiveSha256")

    @property
    def source_archive_url(self) -> str:
        return f"{str(self.repository).rstrip('/')}/archive/{self.commit}.tar.gz"


class SourcesLock(BaseModel):
    libraryofjuggling: LibraryOfJugglingLock


def load_sources_lock(path: Path | None = None) -> SourcesLock:
    lock_path = path or sources_lock_path()
    payload: dict[str, Any] = json.loads(lock_path.read_text(encoding="utf-8"))
    return SourcesLock.model_validate(payload)

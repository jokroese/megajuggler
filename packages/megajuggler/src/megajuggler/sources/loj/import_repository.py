from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from typing import Any

from megajuggler.paths import interim_loj_dir, loj_media_dir, loj_repository_dir
from megajuggler.sources.loj.media import extract_media_archive
from megajuggler.sources.loj.parse import parse_catalogue, parse_trick_page

CATALOGUE_PATH = Path("_data") / "tricks.yml"


def import_repository(
    repository_dir: Path | None = None,
    *,
    output_dir: Path | None = None,
    media_archive: Path | None = None,
    media_output_dir: Path | None = None,
) -> Path:
    """Import the static Library of Juggling repository into interim source data."""
    repository_dir = (repository_dir or loj_repository_dir()).resolve()
    output_dir = output_dir or interim_loj_dir()
    media_output_dir = media_output_dir or loj_media_dir()

    catalogue_path = repository_dir / CATALOGUE_PATH
    if not catalogue_path.is_file():
        msg = f"Library of Juggling catalogue not found: {catalogue_path}"
        raise FileNotFoundError(msg)

    entries = parse_catalogue(catalogue_path.read_text(encoding="utf-8"))
    tricks: list[dict[str, Any]] = []
    primary_media_urls: list[str] = []

    for entry in entries:
        page_path = repository_path(repository_dir, entry.relative_path)
        if not page_path.is_file():
            msg = f"Library of Juggling trick page not found: {page_path}"
            raise FileNotFoundError(msg)

        trick = parse_trick_page(
            page_path.read_text(encoding="utf-8"),
            source_url=str(entry.source_url),
            relative_path=entry.relative_path,
        )
        trick_data = trick.model_dump(mode="json")
        trick_data["title"] = entry.title
        trick_data["difficulty"] = entry.difficulty
        trick_data["object_count"] = entry.object_count
        tricks.append(trick_data)

        media = trick_data.get("media")
        if isinstance(media, list) and media and isinstance(media[0], dict):
            source_url = media[0].get("url")
            if isinstance(source_url, str):
                primary_media_urls.append(source_url)

    if media_archive is not None:
        extract_media_archive(media_archive, primary_media_urls, output_dir=media_output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "tricks.json"
    output_path.write_text(json.dumps(tricks, indent=2) + "\n", encoding="utf-8")
    return output_path


def repository_path(repository_dir: Path, relative_path: str) -> Path:
    path = PurePosixPath(relative_path)
    if path.is_absolute() or ".." in path.parts:
        msg = f"Invalid Library of Juggling repository path: {relative_path}"
        raise ValueError(msg)
    return repository_dir.joinpath(*path.parts)

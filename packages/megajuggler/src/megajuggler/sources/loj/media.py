from __future__ import annotations

import shutil
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse
from zipfile import ZipFile, ZipInfo


def media_cache_path(url: str) -> Path:
    parsed = urlparse(url)
    relative = PurePosixPath(unquote(parsed.path).lstrip("/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        msg = f"Invalid Library of Juggling media URL: {url}"
        raise ValueError(msg)
    return Path(*relative.parts)


def extract_media_archive(
    archive_path: Path,
    source_urls: Iterable[str],
    *,
    output_dir: Path,
) -> list[Path]:
    """Extract only the primary animations needed by the public data build."""
    wanted = {media_cache_path(url) for url in source_urls}

    with ZipFile(archive_path) as archive:
        selected = select_archive_members(archive.infolist(), wanted)
        if output_dir.exists():
            shutil.rmtree(output_dir)

        written: list[Path] = []
        for relative_path, member in selected.items():
            output_path = output_dir / relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, output_path.open("wb") as destination:
                shutil.copyfileobj(source, destination)
            written.append(output_path)

    return sorted(written)


def select_archive_members(members: list[ZipInfo], wanted: set[Path]) -> dict[Path, ZipInfo]:
    files_by_name: dict[str, list[ZipInfo]] = {}
    for member in members:
        if member.is_dir():
            continue
        filename = PurePosixPath(member.filename).name
        files_by_name.setdefault(filename, []).append(member)

    selected: dict[Path, ZipInfo] = {}
    missing: list[str] = []
    for relative_path in sorted(wanted):
        wanted_parts = PurePosixPath(relative_path.as_posix()).parts
        candidates = [
            member
            for member in files_by_name.get(relative_path.name, [])
            if PurePosixPath(member.filename).parts[-len(wanted_parts) :] == wanted_parts
        ]
        if len(candidates) != 1:
            missing.append(relative_path.as_posix())
            continue
        selected[relative_path] = candidates[0]

    if missing:
        msg = "Media archive is missing required animations: " + ", ".join(missing)
        raise FileNotFoundError(msg)

    return selected

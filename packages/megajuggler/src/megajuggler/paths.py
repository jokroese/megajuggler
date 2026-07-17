from __future__ import annotations

from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Find the repository root by walking upwards to pyproject.toml + package.json."""
    current = (start or Path.cwd()).resolve()
    for path in [current, *current.parents]:
        if (path / "pyproject.toml").exists() and (path / "package.json").exists():
            return path
    msg = f"Could not find repo root from {current}"
    raise RuntimeError(msg)


def data_dir() -> Path:
    return find_repo_root() / "data"


def sources_lock_path() -> Path:
    return find_repo_root() / "sources.lock.json"


def sources_dir() -> Path:
    return data_dir() / "sources"


def loj_sources_dir() -> Path:
    return sources_dir() / "libraryofjuggling"


def loj_repository_dir() -> Path:
    return loj_sources_dir() / "repository"


def loj_source_archive_path() -> Path:
    return loj_sources_dir() / "source.tar.gz"


def loj_media_archive_path() -> Path:
    return loj_sources_dir() / "juggling_gifs.zip"


def loj_media_dir() -> Path:
    return loj_sources_dir() / "media"


def interim_loj_dir() -> Path:
    return data_dir() / "interim" / "loj"


def public_data_dir() -> Path:
    return data_dir() / "public"


def public_media_dir() -> Path:
    return public_data_dir() / "media" / "loj"


def web_static_data_dir() -> Path:
    return find_repo_root() / "apps" / "web" / "static" / "data"


def web_static_media_dir() -> Path:
    return web_static_data_dir() / "media" / "loj"

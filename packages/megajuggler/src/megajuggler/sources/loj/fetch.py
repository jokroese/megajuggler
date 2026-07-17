from __future__ import annotations

import hashlib
import shutil
import tarfile
import tempfile
from pathlib import Path

import httpx
import typer

from megajuggler.paths import (
    loj_media_archive_path,
    loj_media_dir,
    loj_repository_dir,
    loj_source_archive_path,
    loj_sources_dir,
)
from megajuggler.sources.lock import LibraryOfJugglingLock, load_sources_lock
from megajuggler.sources.loj.import_repository import import_repository

USER_AGENT = "megajuggler/0.1 (+https://github.com/jokroese/megajuggler)"
COMMIT_MARKER = ".source-commit"


def fetch_library_of_juggling(*, force: bool = False) -> Path:
    """Download, verify, and extract the pinned Library of Juggling sources."""
    lock = load_sources_lock().libraryofjuggling
    sources_dir = loj_sources_dir()
    sources_dir.mkdir(parents=True, exist_ok=True)

    source_archive = loj_source_archive_path()
    media_archive = loj_media_archive_path()
    repository_dir = loj_repository_dir()

    ensure_cached_file(
        url=lock.source_archive_url,
        output_path=source_archive,
        expected_sha256=lock.source_archive_sha256,
        force=force,
    )
    ensure_cached_file(
        url=str(lock.media_archive_url),
        output_path=media_archive,
        expected_sha256=lock.media_archive_sha256,
        force=force,
    )
    ensure_repository_extracted(
        source_archive,
        repository_dir,
        commit=lock.commit,
        force=force,
    )
    import_repository(
        repository_dir,
        media_archive=media_archive,
        media_output_dir=loj_media_dir(),
    )
    return sources_dir


def ensure_cached_file(
    *,
    url: str,
    output_path: Path,
    expected_sha256: str,
    force: bool = False,
) -> None:
    if output_path.is_file() and not force:
        digest = sha256_file(output_path)
        if digest == expected_sha256:
            typer.echo(f"Already cached: {output_path}")
            return
        typer.echo(f"Checksum mismatch for {output_path}; re-downloading.")

    download_file(url=url, output_path=output_path)
    digest = sha256_file(output_path)
    if digest != expected_sha256:
        output_path.unlink(missing_ok=True)
        msg = f"Checksum mismatch for {url}: expected {expected_sha256}, got {digest}"
        raise ValueError(msg)
    typer.echo(f"Verified {output_path}")


def ensure_repository_extracted(
    source_archive: Path,
    repository_dir: Path,
    *,
    commit: str,
    force: bool = False,
) -> None:
    marker_path = loj_sources_dir() / COMMIT_MARKER
    if (
        not force
        and repository_dir.is_dir()
        and (repository_dir / "_data" / "tricks.yml").is_file()
        and marker_path.is_file()
        and marker_path.read_text(encoding="utf-8").strip() == commit
    ):
        typer.echo(f"Already extracted: {repository_dir}")
        return

    extract_source_archive(source_archive, repository_dir)
    marker_path.write_text(commit + "\n", encoding="utf-8")
    typer.echo(f"Extracted repository to {repository_dir}")


def extract_source_archive(source_archive: Path, repository_dir: Path) -> None:
    if repository_dir.exists():
        shutil.rmtree(repository_dir)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        with tarfile.open(source_archive, "r:gz") as archive:
            archive.extractall(tmp_dir, filter="data")

        children = [path for path in tmp_dir.iterdir() if path.is_dir()]
        if len(children) != 1:
            msg = f"Expected a single top-level directory in {source_archive}"
            raise ValueError(msg)

        shutil.move(str(children[0]), str(repository_dir))


def download_file(*, url: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = output_path.with_suffix(output_path.suffix + ".partial")
    with httpx.Client(
        timeout=60.0,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            with partial_path.open("wb") as handle:
                for chunk in response.iter_bytes():
                    handle.write(chunk)
    partial_path.replace(output_path)
    typer.echo(f"Fetched {url} -> {output_path}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def loj_lock() -> LibraryOfJugglingLock:
    return load_sources_lock().libraryofjuggling

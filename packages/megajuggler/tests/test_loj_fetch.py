from __future__ import annotations

import hashlib
import tarfile
from pathlib import Path

import pytest
from megajuggler.sources.lock import load_sources_lock
from megajuggler.sources.loj.fetch import (
    ensure_cached_file,
    ensure_repository_extracted,
    extract_source_archive,
    sha256_file,
)


def test_load_sources_lock() -> None:
    lock = load_sources_lock()
    assert lock.libraryofjuggling.commit == "7c4115936c31909429efc7e7a634055f9a849d0f"
    assert lock.libraryofjuggling.source_archive_url.endswith(
        "/archive/7c4115936c31909429efc7e7a634055f9a849d0f.tar.gz"
    )


def test_ensure_cached_file_skips_matching_checksum(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_path = tmp_path / "archive.bin"
    output_path.write_bytes(b"cached-bytes")
    digest = sha256_file(output_path)
    calls: list[str] = []

    def fake_download(*, url: str, output_path: Path) -> None:
        calls.append(url)
        output_path.write_bytes(b"downloaded")

    monkeypatch.setattr("megajuggler.sources.loj.fetch.download_file", fake_download)

    ensure_cached_file(
        url="https://example.com/archive.bin",
        output_path=output_path,
        expected_sha256=digest,
        force=False,
    )
    assert calls == []
    assert output_path.read_bytes() == b"cached-bytes"


def test_ensure_cached_file_redownloads_on_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_path = tmp_path / "archive.bin"
    output_path.write_bytes(b"stale")
    expected = hashlib.sha256(b"fresh-bytes").hexdigest()

    def fake_download(*, url: str, output_path: Path) -> None:
        output_path.write_bytes(b"fresh-bytes")

    monkeypatch.setattr("megajuggler.sources.loj.fetch.download_file", fake_download)

    ensure_cached_file(
        url="https://example.com/archive.bin",
        output_path=output_path,
        expected_sha256=expected,
        force=False,
    )
    assert output_path.read_bytes() == b"fresh-bytes"


def test_ensure_cached_file_rejects_bad_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_path = tmp_path / "archive.bin"

    def fake_download(*, url: str, output_path: Path) -> None:
        output_path.write_bytes(b"wrong")

    monkeypatch.setattr("megajuggler.sources.loj.fetch.download_file", fake_download)

    with pytest.raises(ValueError, match="Checksum mismatch"):
        ensure_cached_file(
            url="https://example.com/archive.bin",
            output_path=output_path,
            expected_sha256=hashlib.sha256(b"expected").hexdigest(),
            force=True,
        )
    assert not output_path.exists()


def test_extract_source_archive(tmp_path: Path) -> None:
    archive_path = tmp_path / "source.tar.gz"
    repository_dir = tmp_path / "repository"
    root = tmp_path / "tree" / "libraryofjuggling-abc"
    catalogue = root / "_data"
    catalogue.mkdir(parents=True)
    (catalogue / "tricks.yml").write_text("- name: Infinity\n", encoding="utf-8")

    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(root, arcname="libraryofjuggling-abc")

    extract_source_archive(archive_path, repository_dir)
    assert (repository_dir / "_data" / "tricks.yml").read_text(encoding="utf-8") == (
        "- name: Infinity\n"
    )


def test_ensure_repository_extracted_skips_matching_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sources_dir = tmp_path / "libraryofjuggling"
    repository_dir = sources_dir / "repository"
    catalogue = repository_dir / "_data"
    catalogue.mkdir(parents=True)
    (catalogue / "tricks.yml").write_text("[]\n", encoding="utf-8")
    (sources_dir / ".source-commit").write_text("abc123\n", encoding="utf-8")
    archive_path = tmp_path / "source.tar.gz"
    archive_path.write_bytes(b"unused")

    monkeypatch.setattr(
        "megajuggler.sources.loj.fetch.loj_sources_dir",
        lambda: sources_dir,
    )
    calls: list[Path] = []

    def fake_extract(source_archive: Path, target_dir: Path) -> None:
        calls.append(source_archive)

    monkeypatch.setattr(
        "megajuggler.sources.loj.fetch.extract_source_archive",
        fake_extract,
    )

    ensure_repository_extracted(
        archive_path,
        repository_dir,
        commit="abc123",
        force=False,
    )
    assert calls == []

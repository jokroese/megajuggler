from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZipFile

from megajuggler.sources.loj.import_repository import import_repository


def test_import_repository_and_media_archive(tmp_path: Path) -> None:
    repository_dir = tmp_path / "libraryofjuggling"
    catalogue_dir = repository_dir / "_data"
    trick_dir = repository_dir / "Tricks" / "3balltricks"
    catalogue_dir.mkdir(parents=True)
    trick_dir.mkdir(parents=True)

    (catalogue_dir / "tricks.yml").write_text(
        """
- name: Infinity
  url: Tricks/3balltricks/Infinity.html
  difficulty: 3
  balls: 3
""".lstrip(),
        encoding="utf-8",
    )
    (trick_dir / "Infinity.html").write_text(
        """
---
layout: default
title: Infinity
---
<h1 id="Trickname">Infinity</h1>
<ul id="otherinfo">
  <li><strong>Difficulty (1-10):</strong> 2</li>
  <li><strong>Prerequisites:</strong> None</li>
</ul>
<img id="jugglinganimation" src="../../JugglingGifs/3balltricks/infinity.gif" />
<p id="description">Infinity is a three ball pattern.</p>
""".lstrip(),
        encoding="utf-8",
    )

    media_archive = tmp_path / "juggling_gifs.zip"
    with ZipFile(media_archive, "w") as archive:
        archive.writestr(
            "juggling_gifs/JugglingGifs/3balltricks/infinity.gif",
            b"GIF89a",
        )

    output_dir = tmp_path / "interim"
    media_output_dir = tmp_path / "raw-media"
    output_path = import_repository(
        repository_dir,
        output_dir=output_dir,
        media_archive=media_archive,
        media_output_dir=media_output_dir,
    )

    tricks = json.loads(output_path.read_text(encoding="utf-8"))
    assert len(tricks) == 1
    assert tricks[0]["title"] == "Infinity"
    assert tricks[0]["difficulty"] == 3
    assert tricks[0]["object_count"] == 3
    assert tricks[0]["description_text"] == "Infinity is a three ball pattern."
    assert (
        media_output_dir / "JugglingGifs" / "3balltricks" / "infinity.gif"
    ).read_bytes() == b"GIF89a"

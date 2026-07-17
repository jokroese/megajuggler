from __future__ import annotations

from pathlib import Path

from megajuggler.sources.loj.parse import LOJ_BASE_URL, parse_catalogue, parse_trick_page

FIXTURES = Path(__file__).parent / "fixtures" / "loj"


def test_parse_catalogue() -> None:
    raw = """
- name: Al's Slide
  url: Tricks/3balltricks/Al'sSlide.html
  difficulty: 4
  balls: 3
  navname: Al's Slide
- name: '441 (Half-Box)'
  url: Tricks/3balltricks/Half-Box(441).html
  difficulty: 4
  balls: 3
  subtricks:
    - name: Reverse 441
      url: Tricks/3balltricks/Reverse441(Half-Box).html
"""
    entries = parse_catalogue(raw, base_url=LOJ_BASE_URL)

    assert [entry.title for entry in entries] == ["Al's Slide", "441 (Half-Box)"]
    assert entries[0].relative_path == "Tricks/3balltricks/Al'sSlide.html"
    assert str(entries[0].source_url) == (
        "https://libraryofjuggling.com/Tricks/3balltricks/Al'sSlide.html"
    )
    assert entries[0].difficulty == 4
    assert entries[0].object_count == 3


def test_parse_trick_page() -> None:
    html = (FIXTURES / "Al'sSlide.html").read_text(encoding="utf-8")
    trick = parse_trick_page(
        html,
        source_url="https://libraryofjuggling.com/Tricks/3balltricks/Al'sSlide.html",
        relative_path="Tricks/3balltricks/Al'sSlide.html",
    )
    assert trick.title == "Al's Slide"
    assert trick.siteswap == "(4x,2x)(2,4x)*"
    assert trick.difficulty == 4
    assert len(trick.prerequisites) == 1
    assert trick.prerequisites[0].title == "Infinity"
    assert trick.prerequisites[0].href == "Infinity.html"
    assert len(trick.tutorials) == 1
    assert trick.tutorials[0].title == "Idiosensory (second trick)"
    assert len(trick.media) == 4
    assert trick.media[0].src == "../../JugglingGifs/3balltricks/alsslide.gif"
    assert trick.description_text is not None
    assert "Al's Slide is a three ball pattern" in trick.description_text

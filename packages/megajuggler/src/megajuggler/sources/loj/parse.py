from __future__ import annotations

import json
import re
from pathlib import PurePosixPath
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from megajuggler.sources.loj.models import (
    LojCatalogueEntry,
    LojMedia,
    LojPrerequisite,
    LojTrickPage,
    LojTutorialLink,
)

LOJ_BASE_URL = "https://libraryofjuggling.com/"


def parse_catalogue(raw: str, *, base_url: str = LOJ_BASE_URL) -> list[LojCatalogueEntry]:
    """Parse the fixed top-level fields in Library of Juggling's tricks.yml."""
    entries: list[LojCatalogueEntry] = []
    current: dict[str, str] = {}

    for line_number, line in enumerate(raw.splitlines(), start=1):
        if line.startswith("- name:"):
            if current:
                entries.append(catalogue_entry(current, base_url=base_url, line_number=line_number))
            current = {"name": parse_catalogue_scalar(line.partition(":")[2])}
            continue

        if not current or not line.startswith("  ") or line.startswith("    "):
            continue

        key, separator, value = line.strip().partition(":")
        if separator and key in {"url", "difficulty", "balls"}:
            current[key] = parse_catalogue_scalar(value)

    if current:
        entries.append(catalogue_entry(current, base_url=base_url, line_number=None))

    if not entries:
        msg = "Library of Juggling catalogue contains no top-level tricks."
        raise ValueError(msg)

    return entries


def catalogue_entry(
    values: dict[str, str], *, base_url: str, line_number: int | None
) -> LojCatalogueEntry:
    location = f" before line {line_number}" if line_number is not None else ""
    missing = [key for key in ("name", "url", "difficulty", "balls") if not values.get(key)]
    if missing:
        msg = f"Incomplete Library of Juggling catalogue entry{location}: {', '.join(missing)}"
        raise ValueError(msg)

    relative_path = values["url"]
    path = PurePosixPath(relative_path)
    if path.is_absolute() or ".." in path.parts or path.suffix != ".html":
        msg = f"Invalid Library of Juggling trick path: {relative_path}"
        raise ValueError(msg)

    try:
        difficulty = int(values["difficulty"])
        object_count = int(values["balls"])
    except ValueError as caught:
        msg = f"Invalid numeric catalogue values for {values['name']}"
        raise ValueError(msg) from caught

    return LojCatalogueEntry(
        title=values["name"],
        relative_path=relative_path,
        source_url=urljoin(base_url, relative_path),
        difficulty=difficulty,
        object_count=object_count,
    )


def parse_catalogue_scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as caught:
            msg = f"Invalid quoted catalogue value: {value}"
            raise ValueError(msg) from caught
        return decoded if isinstance(decoded, str) else str(decoded)
    if len(value) >= 2 and value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def parse_trick_page(
    html: str,
    *,
    source_url: str,
    relative_path: str | None = None,
) -> LojTrickPage:
    """Parse a Library of Juggling trick source page."""
    soup = BeautifulSoup(html, "html.parser")
    title = parse_title(soup)

    siteswap: str | None = None
    difficulty: int | None = None
    prerequisites: list[LojPrerequisite] = []
    for item in soup.select("#otherinfo li"):
        label = parse_info_label(item)
        if label is None:
            continue
        if label == "siteswap":
            siteswap = parse_info_value(item)
        elif label.startswith("difficulty"):
            difficulty = parse_difficulty(parse_info_value(item))
        elif label == "prerequisites":
            prerequisites = parse_prerequisites(item, source_url=source_url)

    tutorials = parse_tutorials(soup, source_url=source_url)
    media = parse_media(soup, source_url=source_url)

    description = soup.select_one("#description")
    description_html = str(description) if description is not None else None
    description_text = (
        clean_text(description.get_text(" ", strip=True)) if description is not None else None
    )

    return LojTrickPage(
        title=title,
        source_url=source_url,
        relative_path=relative_path,
        siteswap=siteswap,
        difficulty=difficulty,
        prerequisites=prerequisites,
        tutorials=tutorials,
        media=media,
        description_text=description_text,
        description_html=description_html,
    )


def parse_title(soup: BeautifulSoup) -> str:
    title = soup.select_one("#Trickname")
    if title is not None:
        return clean_text(title.get_text(" ", strip=True))

    document_title = soup.title.get_text(" ", strip=True) if soup.title is not None else ""
    document_title = re.sub(r"^Library of Juggling\s*-\s*", "", document_title)
    if document_title:
        return clean_text(document_title)

    msg = "Could not parse trick title"
    raise ValueError(msg)


def parse_info_label(item: Tag) -> str | None:
    strong = item.find("strong")
    if strong is None:
        return None
    text = clean_text(strong.get_text(" ", strip=True))
    return text.rstrip(":").lower()


def parse_info_value(item: Tag) -> str | None:
    text = clean_text(item.get_text(" ", strip=True))
    if ":" not in text:
        return None
    value = text.split(":", maxsplit=1)[1].strip()
    return value or None


def parse_difficulty(value: str | None) -> int | None:
    if value is None:
        return None
    match = re.search(r"\d+", value)
    return int(match.group(0)) if match else None


def parse_info_fragment(item: Tag) -> BeautifulSoup | None:
    """Extract the content associated with the first labelled field.

    Some Library of Juggling pages put multiple labelled fields, such as
    "Prerequisites" and "Related Tricks", in the same list item. Stop at
    the next label so links from later fields are not treated as prerequisites.
    """
    label = item.find("strong")
    if label is None:
        return None

    parts: list[str] = []
    for sibling in label.next_siblings:
        if isinstance(sibling, Tag) and sibling.name == "strong":
            break
        parts.append(str(sibling))

    return BeautifulSoup("".join(parts), "html.parser")


def parse_prerequisites(item: Tag, *, source_url: str) -> list[LojPrerequisite]:
    fragment = parse_info_fragment(item)
    if fragment is None:
        return []

    anchors = fragment.select("a[href]")
    if anchors:
        return [
            LojPrerequisite(
                title=clean_text(anchor.get_text(" ", strip=True)),
                href=str(anchor["href"]),
                url=urljoin(source_url, str(anchor["href"])),
            )
            for anchor in anchors
        ]

    value = clean_text(fragment.get_text(" ", strip=True))
    if not value or value.lower() in {"none", "n/a"}:
        return []
    return [LojPrerequisite(title=value)]


def parse_tutorials(soup: BeautifulSoup, *, source_url: str) -> list[LojTutorialLink]:
    tutorials: list[LojTutorialLink] = []
    tutorial_list = soup.select_one("#tutoriallist")
    if tutorial_list is None:
        return tutorials

    for anchor in tutorial_list.select("a[href]"):
        tutorials.append(
            LojTutorialLink(
                title=clean_text(anchor.get_text(" ", strip=True)),
                url=urljoin(source_url, str(anchor["href"])),
            )
        )
    return tutorials


def parse_media(soup: BeautifulSoup, *, source_url: str) -> list[LojMedia]:
    media: list[LojMedia] = []
    for image in soup.select("img[src]"):
        image_id = image.get("id")
        raw_classes = image.get("class")
        classes = set(raw_classes if isinstance(raw_classes, list) else [])
        if image_id != "jugglinganimation" and "smallanim" not in classes:
            continue
        src = str(image["src"])
        media.append(
            LojMedia(
                kind="animation",
                src=src,
                url=urljoin(source_url, src),
                width=parse_int(image.get("width")),
                height=parse_int(image.get("height")),
            )
        )
    return media


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value))
    except ValueError:
        return None

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class LojCatalogueEntry(BaseModel):
    title: str
    relative_path: str
    source_url: HttpUrl | str
    difficulty: int = Field(ge=1, le=10)
    object_count: int = Field(gt=0)


class LojTutorialLink(BaseModel):
    title: str
    url: HttpUrl | str


class LojMedia(BaseModel):
    kind: str
    src: str
    url: HttpUrl | str
    width: int | None = None
    height: int | None = None


class LojPrerequisite(BaseModel):
    title: str
    href: str | None = None
    url: HttpUrl | str | None = None


class LojTrickPage(BaseModel):
    source_id: str = "library-of-juggling"
    title: str
    source_url: HttpUrl | str
    relative_path: str | None = None
    siteswap: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=10)
    prerequisites: list[LojPrerequisite] = Field(default_factory=list[LojPrerequisite])
    tutorials: list[LojTutorialLink] = Field(default_factory=list[LojTutorialLink])
    media: list[LojMedia] = Field(default_factory=list[LojMedia])
    description_text: str | None = None
    description_html: str | None = None

from __future__ import annotations

from typing import Annotated

import typer

from megajuggler.export.public_data import build_public_tricks
from megajuggler.paths import loj_media_archive_path, loj_repository_dir
from megajuggler.sources.loj.fetch import fetch_library_of_juggling
from megajuggler.sources.loj.import_repository import import_repository

app = typer.Typer(help="Megajuggler data tooling.")

loj_app = typer.Typer(help="Library of Juggling source commands.")
data_app = typer.Typer(help="Canonical data build commands.")
schema_app = typer.Typer(help="Schema export commands.")

app.add_typer(loj_app, name="loj")
app.add_typer(data_app, name="data")
app.add_typer(schema_app, name="schema")

ForceOption = Annotated[
    bool,
    typer.Option("--force", help="Re-download and re-extract even when the cache matches."),
]
CopyToWebStaticOption = Annotated[
    bool,
    typer.Option(help="Copy generated public data into apps/web/static/data."),
]


@loj_app.command("fetch")
def loj_fetch(force: ForceOption = False) -> None:
    """Download and extract the pinned Library of Juggling source archives."""
    sources_dir = fetch_library_of_juggling(force=force)
    typer.echo(f"Library of Juggling sources ready at {sources_dir}")


@data_app.command("build")
def data_build(
    copy_to_web_static: CopyToWebStaticOption = True,
) -> None:
    """Build validated public JSON data from the local source cache."""
    repository_dir = loj_repository_dir()
    media_archive = loj_media_archive_path()
    if not repository_dir.is_dir():
        msg = (
            f"Missing local Library of Juggling repository at {repository_dir}. "
            "Run `megajuggler loj fetch` first."
        )
        raise typer.BadParameter(msg)
    if not media_archive.is_file():
        msg = (
            f"Missing local Library of Juggling media archive at {media_archive}. "
            "Run `megajuggler loj fetch` first."
        )
        raise typer.BadParameter(msg)

    interim_path = import_repository(
        repository_dir,
        media_archive=media_archive,
    )
    typer.echo(f"Wrote {interim_path}")
    output_path = build_public_tricks(copy_to_web_static=copy_to_web_static)
    typer.echo(f"Wrote {output_path}")


@schema_app.command("export")
def schema_export() -> None:
    """Export canonical JSON Schema."""
    typer.echo("TODO: export JSON Schema")


if __name__ == "__main__":
    app()

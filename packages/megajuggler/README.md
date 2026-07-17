# megajuggler

Python data tooling for Megajuggler.

The source adapters live under `megajuggler.sources`. Library of Juggling is
fetched from pinned upstream archives into `data/sources/libraryofjuggling`
rather than scraped from the deployed website. This keeps the canonical build
ready for additional sources without retaining a network crawler for an archive
that is no longer updated.

## Requirements

Building public media requires `ffmpeg` on `PATH`. Library of Juggling GIFs are
extracted into `data/sources/libraryofjuggling/media` and converted to MP4
during `data build`. GIFs are ingestion inputs only and are not included in
production output.

## Commands

```bash
uv run megajuggler loj fetch
uv run megajuggler data build
uv run megajuggler schema export
```

`loj fetch` reads `sources.lock.json`, downloads the pinned commit tarball and
animation archive when the local cache does not already match, verifies
SHA-256 checksums, and extracts the repository plus primary animations under
`data/sources/libraryofjuggling`. `data build` then imports from that cache and
writes `data/public` plus `apps/web/static/data`.

# Megajuggler

A web app to guide you through learning new juggling tricks.

## Setup

Install the pinned development tools:

```bash
mise install
```

Then install the project dependencies.

With mise activated in your shell:

```bash
just install
```

Without shell activation:

```bash
mise exec -- just install
```

mise installs and selects the pinned tools. just is the repository’s
command interface.

The examples below assume mise is activated. In a cold shell, prefix any
command with `mise exec --`, for example:

```bash
mise exec -- just check
```

Source imports and media conversion require `ffmpeg`. Building the deployable
web application does not: its validated public dataset is committed under
`apps/web/static/data`.

## Update public data

Upstream sources are pinned in `sources.lock.json`. Fetch them into the local
cache, rebuild the public dataset, then commit the reviewed output:

```bash
just fetch-loj
just data
git add apps/web/static/data sources.lock.json
```

`just fetch-loj` downloads the pinned Library of Juggling commit tarball and
animation archive, verifies their SHA-256 checksums, and extracts them under
`data/sources/libraryofjuggling`. Matching cached files are reused. `just data`
consumes only that local cache and verifies the generated public dataset.

Source fetch is intentionally separate from application deployment. Coolify and
CI build only from the reviewed, committed public dataset and never contact
upstream.

## Develop

```bash
just dev
```

To rebuild the cached data before starting the development server:

```bash
just dev-data
```

## Build

```bash
just build
```

The static SvelteKit output is written to `apps/web/build`.

## Preview the production build

```bash
just preview
```

This serves the generated static output using Vite’s local preview server.
Coolify provides the production static web server.

## Check

```bash
just check
```

## Deploy with Coolify

Configure the repository as a static Nixpacks application:

- Build pack: Nixpacks
- Base directory: `/`
- Static site: enabled
- Install command: `pnpm install --frozen-lockfile`
- Build command: `pnpm run build:web`
- Publish directory: `/apps/web/build`
- Health-check path: `/`

Public data and MP4 animations are committed under `apps/web/static/data`.
Do not run the source fetch or FFmpeg pipeline during deployment.

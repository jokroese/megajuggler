# Megajuggler web app

SvelteKit front end for Megajuggler: mark juggling tricks you can do, then see what you're ready to learn next.

Progress is stored in the browser (`localStorage`) on this device only. Users can export and restore a JSON backup from the settings menu.

## Local development

From the repository root (with mise activated):

```bash
just install
just dev
```

Or from this package:

```bash
pnpm install
pnpm run dev
```

Open the printed local URL. The app serves trick data and animations from `static/data`.

## Data flow

1. Upstream Library of Juggling sources are fetched and normalised by the monorepo data pipeline (`just fetch-loj`, `just data`).
2. The reviewed public dataset is committed under `static/data` (`tricks.json`, skill units, MP4 animations).
3. At runtime the app fetches `/data/tricks.json`, buckets tricks by known / ready to learn / not ready yet using prerequisites and the user's local known-trick set, and renders filterable sections.

Deployment builds only from the committed public dataset; it does not fetch upstream sources.

## Build commands

| Command | Purpose |
|---------|---------|
| `pnpm run dev` | Development server |
| `pnpm run build` | Production static build → `build/` |
| `pnpm run preview` | Preview the production build |
| `pnpm run check` | `svelte-check` / TypeScript |
| `pnpm run test` | Unit tests (Vitest) |

From the repo root, prefer `just dev`, `just build`, `just preview`, and `just check`.

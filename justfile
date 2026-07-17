install:
    pnpm install --frozen-lockfile
    uv sync --all-packages --frozen

verify-data:
    pnpm run verify:public-data

dev:
    pnpm run dev

dev-data:
    pnpm run dev:data

fetch-loj:
    uv run megajuggler loj fetch

data:
    uv run megajuggler data build
    pnpm run verify:public-data

schema:
    uv run megajuggler schema export

build:
    pnpm run build:web

preview: build
    pnpm run preview

check:
    pnpm run verify:public-data
    pnpm run check
    pnpm run typecheck
    pnpm run test

fix:
    pnpm exec biome check --write .
    uv run ruff check --fix .
    uv run ruff format .

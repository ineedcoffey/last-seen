#!/usr/bin/env bash
# Build the WebOnline source-code zip: tests and lint first, then `git archive` of HEAD.
# Only committed files are packed, so .venv/, dist/, docs/lectures/ and caches never leak in.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! git diff --quiet HEAD; then
  echo "warning: uncommitted changes are NOT in the zip (it packs HEAD)" >&2
fi
uv run pytest -q
uv run ruff check .
mkdir -p dist
git archive --format=zip --prefix=LastSeen/ -o dist/LastSeen_SENG465_source.zip HEAD
echo "wrote dist/LastSeen_SENG465_source.zip"

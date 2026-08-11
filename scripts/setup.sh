#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "Memento currently requires macOS."
    exit 1
fi

if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew is required."
    echo "Install it from https://brew.sh/"
    exit 1
fi

if command -v uv >/dev/null 2>&1; then
    UV="$(command -v uv)"
else
    echo "Installing uv..."
    brew install uv
    UV="$(command -v uv)"
fi

cd "$PROJECT_DIR"

"$UV" python install 3.12
"$UV" sync --python 3.12

exec "$UV" run python scripts/setup.py
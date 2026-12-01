#!/usr/bin/env bash
# Optional second pass through Codex.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$HERE/cleanse.py" "$@"

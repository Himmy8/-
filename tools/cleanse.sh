#!/usr/bin/env bash
# Optional rival-family pass, based on SlopMonster's workflow (MIT).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$HERE/cleanse.py" "$@"

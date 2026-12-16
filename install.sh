#!/usr/bin/env bash
# Installs Pair Agent into ~/.claude and ~/.gemini. See tools/install_home.py --help
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys" >/dev/null 2>&1; then
        exec "$c" "${DIR}/tools/install_home.py" "$@"
    fi
done
echo "[pair-agent] ERROR: python not found. Nothing was installed." >&2
exit 1

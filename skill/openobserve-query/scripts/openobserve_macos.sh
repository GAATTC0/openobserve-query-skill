#!/bin/bash
set -euo pipefail
set +x
umask 077

skill_root="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$skill_root/scripts/openobserve_client.py" "$@"

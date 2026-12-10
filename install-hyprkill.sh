#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if (($# == 0)); then set -- install; fi
exec python3 -B "$base/profiles/fedora/install/hyprkill_deploy.py" "$@"

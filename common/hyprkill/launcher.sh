#!/usr/bin/env bash
set -euo pipefail
app="${XDG_DATA_HOME:-$HOME/.local/share}/hyprkill/cli.py"
case ${0##*/} in
    hyprkill-theme) set -- theme "$@" ;;
    hyprkill-power) set -- power "$@" ;;
    hyprixe-theme) set -- _legacy-theme "$@" ;;
esac
exec python3 -B "$app" "$@"

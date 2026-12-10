#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if (($# == 0)); then set -- install; fi
if [[ $1 == bootstrap ]]; then
    shift
    dry=false
    offline=()
    core=()
    for arg in "$@"; do
        case "$arg" in
            --dry-run) dry=true; core+=("$arg") ;;
            --offline) offline+=("$arg") ;;
            --with-copr|--build-runtime|--no-packages|--sddm) core+=("$arg") ;;
            *) exec python3 -B "$base/profiles/fedora/install/hyprkill_deploy.py" "$@" ;;
        esac
    done
    bash "$base/profiles/fedora/install/install.sh" native "${core[@]}"
    if $dry; then
        printf '%s\n' './install-hyprkill.sh install'
        exit 0
    fi
    set -- install "${offline[@]}"
fi
exec python3 -B "$base/profiles/fedora/install/hyprkill_deploy.py" "$@"

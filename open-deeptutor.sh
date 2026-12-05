#!/usr/bin/bash
set -euo pipefail

XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
FLAGS_FILE="$XDG_CONFIG_HOME/open-deeptutor-flags.conf"

declare -a USER_FLAGS=()
if [[ -f "$FLAGS_FILE" ]]; then
    while IFS= read -r line || [[ -n "$line" ]]; do
        [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue
        read -ra parts <<< "$line"
        USER_FLAGS+=("${parts[@]}")
    done < "$FLAGS_FILE"
fi

exec /opt/open-deeptutor/open-deeptutor "${USER_FLAGS[@]}" "$@"

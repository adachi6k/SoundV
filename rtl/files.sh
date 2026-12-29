#!/bin/bash
# Resolve the official LM Small file list relative to its own directory.
set -eu
rtl=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$rtl/lm.env"
lm=$(realpath -m "${LM:-$rtl/../build/goma-lm}")
flags="-DSYNTHESIS -I$lm/src"

# The pinned LM declares the Gowin forwarding attribute on the RF array.
# Check both the source and the expanded file after Morty has rewritten it.
check_rf_attribute() {
    if ! grep -Eq '^[[:space:]]*[(][*][[:space:]]*syn_ramstyle[[:space:]]*=[[:space:]]*"rw_check"[[:space:]]*[*][)][[:space:]]*logic.*rf[[:space:]]*\[' "$1"; then
        echo "Missing Gowin rw_check on the register file in $1. Use Goma LM $LM_TAG." >&2
        return 1
    fi
}

soundv_sources() {
    local dir=$lm/target/small path
    if [[ ! -r $dir/rtl.f ]]; then
        echo "Missing $dir/rtl.f. Run make lm or set LM to Goma LM $LM_TAG." >&2
        return 1
    fi
    check_rf_attribute "$lm/src/rf_2r1w.sv" || return 1
    files=()
    while IFS= read -r path || [[ -n $path ]]; do
        [[ -n $path ]] || continue
        if [[ ! -f $dir/$path || $path != *.sv ]]; then
            echo "Invalid LM Small source: $dir/$path" >&2
            return 1
        fi
        files+=("$(realpath "$dir/$path")")
    done < "$dir/rtl.f"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    dest=${1:-build/rtl}
    soundv_sources
    mkdir -p "$dest"
    printf '%s\n' -DSYNTHESIS "-I$lm/src" "${files[@]}" "$rtl/soundv.sv" >"$dest/soundv.f"
fi

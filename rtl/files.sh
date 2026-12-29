#!/bin/bash
# Resolve the official LM Small file list relative to its own directory.
set -eu
rtl=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$rtl/lm.env"
lm=$(realpath -m "${LM:-$rtl/../build/goma-lm}")
flags="-DSYNTHESIS -I$lm/src"

soundv_sources() {
    local dir=$lm/target/small path
    if [[ ! -r $dir/rtl.f ]]; then
        echo "Missing $dir/rtl.f. Run make lm or set LM to Goma LM $LM_TAG." >&2
        return 1
    fi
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

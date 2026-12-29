#!/bin/bash
set -eu
source "$(dirname "$0")/files.sh"
soundv_sources
mkdir -p build/release
tmp=$(mktemp -d build/release/tmp.XXXXXXXX)
trap 'rm -f "$tmp/raw.sv" "$tmp/soundv.sv"; rmdir "$tmp"' EXIT

# Share include guards across the files in LM Small's compilation unit.
"${MORTY:-morty}" --propagate_defines -D SYNTHESIS -I "$lm/src" \
    --prefix soundv_ --exclude-rename soundv \
    "${files[@]}" "$rtl/soundv.sv" -o "$tmp/raw.sv"
{
    echo "// SoundV with Goma LM $LM_TAG ($LM_COMMIT)"
    echo "// https://github.com/adachi6k/SoundV + https://github.com/adachi6k/goma-lm"
    echo "// Morty expanded SYNTHESIS sources and prefixed internal names with soundv_."
    echo "// SPDX-License-Identifier: Apache-2.0"
    # Drop Morty's timestamp so identical inputs produce identical releases.
    sed '1{/^\/\/ Compiled by morty-/d;}' "$tmp/raw.sv"
    sed 's|^|// |' LICENSE
} > "$tmp/soundv.sv"
check_rf_attribute "$tmp/soundv.sv"
verilator --lint-only --top soundv "$tmp/soundv.sv"
mv "$tmp/soundv.sv" build/release/soundv.sv

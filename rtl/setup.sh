#!/bin/bash
# Do not change the branch or files in an existing checkout.
set -eu
source "$(dirname "$0")/files.sh"
if [[ ! -e $lm ]]; then
    if [[ -n ${LM:-} && $lm != "$(dirname "$rtl")/build/goma-lm" ]]; then
        echo "LM must point to an existing checkout: $lm" >&2
        exit 1
    fi
    git clone --depth 1 --branch "$LM_TAG" "$LM_URL" "$lm"
fi
revision=$(git -C "$lm" rev-parse HEAD)
if [[ $revision != "$LM_COMMIT" ]]; then
    echo "Expected Goma LM $LM_TAG ($LM_COMMIT), found $revision in $lm" >&2
    exit 1
fi
git -C "$lm" diff --exit-code --quiet HEAD -- src target/small scripts/lm_isa.py || {
    echo "Modified LM source in $lm" >&2
    exit 1
}
soundv_sources
echo "Goma LM $LM_TAG ($revision) target/small"

#!/bin/bash
# Package a fresh build from committed sources, independent of local build caches.
set -euo pipefail
source rtl/files.sh
export LM="$lm"
export LM_TAG LM_COMMIT LM_URL
revision=$(git rev-parse HEAD)
git diff --quiet HEAD -- || {
    echo "Commit tracked changes first. Packaging uses git archive HEAD." >&2
    exit 1
}
mkdir -p build
stage=$(mktemp -d "$PWD/build/package.XXXXXX")
dest=$PWD/build/soundv-27mhz.zip
git archive "$revision" | tar -x -C "$stage"
cd "$stage"
make release-test
python3 scripts/package.py "$revision"
mkdir verify
cd verify
unset LM LM_COMMIT LM_TAG LM_URL
unzip -q ../soundv.zip
sha256sum -c SHA256SUMS
make check
cp ../soundv.zip "$dest"
echo "Verified $dest"

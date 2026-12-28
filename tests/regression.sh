#!/bin/bash
# Run from the SoundV root. Keep the release DUT independent of the SV file list.
set -euo pipefail
source rtl/files.sh
export LM="$lm"
pin=588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b
legacy=e6b08e2d8c3649cf53d6c80e40653d187ee7a7d1
revision=$(git -C "$LM" rev-parse HEAD)
local_target=no
if [[ -f $LM/target/local_zmmul/direct.sv ]]; then local_target=yes; fi
echo "LM=$revision local_zmmul=$local_target"
if [[ ( $revision != "$pin" && $revision != "$legacy" ) || $local_target != no ]]; then
    echo "Expected an unmodified LM at $pin or $legacy" >&2
    exit 1
fi
git -C "$LM" diff --exit-code --quiet HEAD -- src target
echo "Host and RTL tools"
make --version | sed -n '1p'
cc --version | sed -n '1p'
python3 --version
"${CROSS:-riscv64-unknown-elf-}gcc" --version | sed -n '1p'
verilator --version
case "$1" in
    pr)
        echo "rtl-test 50 MHz, boot-test, game-test and example-test 27 MHz"
        make rtl-test boot-test game-test example-test
        ;;
    release)
        echo "Exported soundv.v at 27 MHz"
        "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -V
        yosys -V
        make game game-demo rtl-export CLOCK_KHZ=27000
        sha256sum build/game/game.bin build/rtl/soundv.v
        verilator --cc --exe --build -j 4 -Wno-fatal --top soundv \
            --Mdir build/rtl/export-test build/rtl/soundv.v "$PWD/tests/boot.cpp"
        build/rtl/export-test/Vsoundv
        ;;
    *) exit 2 ;;
esac
echo "PASS $1 regression"

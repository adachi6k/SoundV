#!/bin/bash
# Run from the SoundV root. Keep the release DUT independent of the SV file list.
set -euo pipefail
source rtl/files.sh
export LM="$lm"
bash rtl/setup.sh
echo "Host and RTL tools"
make --version | sed -n '1p'
cc --version | sed -n '1p'
python3 --version
"${CROSS:-riscv64-unknown-elf-}gcc" --version | sed -n '1p'
verilator --version
case "$1" in
    pr)
        bash tests/standalone.sh
        echo "rtl-test 50 MHz, boot-test, game-test and example-test 27 MHz"
        make rtl-test boot-test game-test example-test
        ;;
    release)
        echo "Exported soundv.v at 27 MHz"
        "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -V
        yosys -V
        make game game-demo rtl-export CLOCK_KHZ=27000
        yosys -q -s tests/export_memories.ys
        sha256sum build/game/game.bin build/rtl/soundv.v
        verilator --cc --exe --build -j 4 -Wno-fatal --top soundv \
            --Mdir build/rtl/export-test build/rtl/soundv.v "$PWD/tests/boot.cpp"
        build/rtl/export-test/Vsoundv
        ;;
    *) exit 2 ;;
esac
echo "PASS $1 regression"

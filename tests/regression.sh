#!/bin/bash
# Run from the SoundV root with the same SystemVerilog sources used for integration.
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
    pr) ;;
    release) make check game-demo loader-test ;;
    *) exit 2 ;;
esac
bash tests/standalone.sh
echo "rtl-test 50 MHz, boot-test, game-test and example-test 27 MHz"
make rtl-test boot-test game-test example-test
sha256sum rtl/soundv.sv build/game/game.bin
echo "PASS $1 regression"

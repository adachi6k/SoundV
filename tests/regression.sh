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
echo "rtl-test 50 MHz, boot-test, game-test, example-test and d2-test 27 MHz"
echo "Small core RV32I_Zmmul and core_dual DSP=1 (+Zba, Zicond, Zilx 0.9, five P 0.61 instructions)"
make rtl-test boot-test game-test example-test d2-test d2-multi-test d2-scene-test d2-matrix d2-audit
make -j3 standard-image standard-custom-image image-test
cmp -n 6144 build/custom/soundv.bin build/standard/soundv.bin
cmp -i 6144 build/custom/soundv.bin build/images/d2scene.bin
make standard-custom-image D2_BANK=build/standard/source.bank D2_PLAN=build/standard/plan.json
cmp build/custom/soundv.bin build/standard/soundv.bin
cmp build/standard/soundv.bin build/standard/reference.bin
make standard-audit standard-example-test
sha256sum rtl/soundv.sv build/game/game.bin
echo "PASS $1 regression"

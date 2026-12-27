#!/bin/bash
set -eu
cd build/music
src=$PWD/../../bench/music
# Skip initial DVI warmup. For the second run initialize the sequencer
# row to the beginning of the rag during the usual BSS clear.
row=$(${CROSS:-riscv64-unknown-elf-}nm music.elf | awk '$3=="row"{print $1}')
test -n "$row"
index=$(((16#$row-0x80000000)/4+1))
sed -e 's/input wire clk, fast/input wire rag_start, clk, fast/' \
    -e 's/rst || warmup<360/rst/' \
    -e "s/step<=2048 ? word_q : 0/step==$index \&\& rag_start ? 200 : step<=2048 ? word_q : 0/" demo.sv > sim.sv
verilator --cc --exe --build -j 4 -Wno-fatal -Wno-WIDTH -Wno-CASEINCOMPLETE \
    --Mdir obj --top demo sound.v tx.v sim.sv "$src/lut4.v" "$src/test.cpp" > sim.log 2>&1
./obj/Vdemo 0
./obj/Vdemo 1

#!/bin/bash
# Use the same two configurations for the source and single-file tests.
set -euo pipefail
out=$1
shift
cross=${CROSS:-riscv64-unknown-elf-}
for profile in small small-dsp; do
    dir="$out/boot-$profile"
    mkdir -p "$dir"
    asm=()
    rtl=()
    if [[ $profile == small-dsp ]]; then
        asm=(-DSMALL_DSP)
        rtl=(tests/dual_ports.sv)
    else
        rtl=("-GSMALL_DSP=1'b0")
    fi
    echo "27 MHz boot and multiply ($profile, $out)"
    "${cross}gcc" -march=rv32i_zmmul_zicsr -mabi=ilp32 -nostdlib -T bench/link.ld \
        "${asm[@]}" tests/cpu.S -o "$dir/cpu.elf"
    "${cross}objcopy" -O binary "$dir/cpu.elf" "$dir/cpu.bin"
    verilator --cc --exe --build -j 4 --top soundv -GCLOCK_KHZ=27000 \
        --Mdir "$dir" "$@" "${rtl[@]}" "$PWD/tests/boot.cpp"
    "$dir/Vsoundv" "$dir/cpu.bin"
done

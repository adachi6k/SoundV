#!/bin/bash
# Use the same configurations for the source and single-file tests.
set -euo pipefail
out=$1
shift
cross=${CROSS:-riscv64-unknown-elf-}
for profile in small small-dsp small-32 small-dsp-32; do
    dir="$out/boot-$profile"
    mkdir -p "$dir"
    asm=()
    rtl=()
    kib=16
    dual=0
    if [[ $profile == small-dsp* ]]; then
        dual=1
        asm=(-DSMALL_DSP)
        rtl=(tests/dual_ports.sv)
    else
        rtl=("-GSMALL_DSP=1'b0")
    fi
    if [[ $profile == *-32 ]]; then
        kib=32
        asm+=(-DRAM32)
    else
        rtl+=(-GRAM_KIB=16)
    fi
    echo "27 MHz boot and multiply ($profile, $out)"
    "${cross}gcc" -march=rv32i_zmmul_zicsr -mabi=ilp32 -nostdlib -T bench/link.ld \
        "${asm[@]}" tests/cpu.S -o "$dir/cpu.elf"
    "${cross}objcopy" -O binary "$dir/cpu.elf" "$dir/cpu.bin"
    verilator --cc --exe --build -j 4 --top soundv -GCLOCK_KHZ=27000 \
        -CFLAGS "-DSV_RAM_KIB=$kib -DTEST_DUAL=$dual" --Mdir "$dir" "$@" "${rtl[@]}" "$PWD/tests/boot.cpp"
    cpu=small
    if ((dual)); then cpu=small-dsp; fi
    python3 bench/image.py "game$kib" "build/images/game$kib.elf" "$dir/recover.bin" --cpu "$cpu"
    "$dir/Vsoundv" "$dir/cpu.bin" "$dir/recover.bin"
done

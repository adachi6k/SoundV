#!/bin/bash
set -eu
out=build/ridge
mkdir -p "$out"
python3 bench/ridge/score.py "$out"
flags=(-O2 -std=c11 -Wall -Wextra -Werror -I"$out" bench/ridge/player.c)
cc -DHOST "${flags[@]}" -o "$out/render"
cross=${CROSS:-riscv64-unknown-elf-}
"${cross}gcc" -march=rv32i_zmmul -mabi=ilp32 -mno-relax -msmall-data-limit=0 -ffreestanding -fstack-usage -nostdlib -T bench/link.ld bench/start.S "${flags[@]}" -o "$out/ridge.elf"
"${cross}size" "$out/ridge.elf"
"${cross}objcopy" -O binary "$out/ridge.elf" "$out/ridge.bin"
"$out/render" > "$out/ridge.raw"
python3 bench/ridge/render.py

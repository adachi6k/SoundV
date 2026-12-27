#!/bin/bash
set -eu
out=build/music
mkdir -p "$out"
python3 bench/music/score.py "$out"
flags=(-O2 -std=c11 -Wall -Wextra -Werror -I"$out" bench/music/player.c)
cc -DHOST "${flags[@]}" -o "$out/render"
"$out/render" >"$out/music.raw"
cross=${CROSS:-riscv64-unknown-elf-}
"${cross}gcc" -march=rv32i_zmmul -mabi=ilp32 -mno-relax -msmall-data-limit=0 -ffreestanding -nostdlib -T bench/link.ld bench/start.S "${flags[@]}" -o "$out/music.elf"
"${cross}size" "$out/music.elf"
"${cross}objcopy" -O binary "$out/music.elf" "$out/music.bin"
python3 bench/music/render.py

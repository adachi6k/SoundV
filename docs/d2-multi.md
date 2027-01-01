# Shared patterns and song slots

The [standard firmware](standard.md) and its generation 3 predecessor
share instruments, waves and drums across eight song slots. All slots
together can use 58 distinct eight-row blocks and 256 order entries.
Use `make standard-image` for the bundled music. The following section
shows how to supply your own material.

## Build

Start with a [single-song bank](d2.md). Split its 512 rows into 64
consecutive blocks of eight. Save this example as `build/plan.json`
after running `make lm`.

```json
[
  {"id": 0, "period": 4022, "order": [0, 1, 0, 2], "loop": 0},
  {"id": 7, "period": 3000, "order": [2, 1, 0], "loop": 1}
]
```

```sh
make standard-custom-image D2_PLAN=build/plan.json D2_BANK=/path/to/input.bank
python3 -B bench/image.py d2scene build/custom/soundv.elf build/verified.bin --cpu small-dsp
cmp build/verified.bin build/custom/soundv.bin
```

This builds the standard six-part mixer with [room control](d2-commands.md#room-control).
Use `build/custom/soundv.elf` for verification and the complete 32 KiB
`build/custom/soundv.bin` for transfer. Choose `SV_SCENE_CAPS | SV_CAP_ROOM`
only for a known compatible image. The generation 4 profile alone does
not distinguish the two mixers.

`make standard-image` always uses the bundled score in `build/standard/`.
For diagnostic comparisons, `make build/images/d2scene.elf` accepts the
same bank and plan but retains the old mixer, which ignores ROOM.

Omit `D2_BANK` to try the diagnostic fixture. Its blocks are identical.
Omit `D2_PLAN` to preserve the original song in slot zero at 4,022
frames per row. The packer rejects scores that exceed capacity.
A generation 2 single-song image (`make build/images/d2.elf`) can
store all 64 distinct blocks at the cost of scene control. No source patterns or tempo values are approximated.

Each order entry selects a source block by index (0–63). A loop points
to an **order position**, counted from zero. Song 7 plays blocks 2, 1, 0
and repeats 1, 0. The period is 256–65,535 stereo frames per row at
48 kHz. With four rows per beat the tempo in BPM is 720,000 / period.
IDs must be unique in 0–7 and include zero.

Send `0x10000007` to start song 7 immediately. PLAY restarts the selected
song, initially zero. Selection resets the row and drum cursors while
preserving oscillator phases, delay history and effects. Invalid or
absent IDs leave playback unchanged. Generation 4 also accepts timing 1
(next beat) and 2 (next bar). Generation 3 ignores timed selections.
See the [host API](d2-commands.md) for capability checks.

## Binary layout

All offsets below are bytes from the start of the 25,624-byte bank.
All 16-bit fields are little-endian. Only the old score region changes.

| Offset | Bytes | Contents |
| --- | ---: | --- |
| 640 | 4 | Pattern count and order entries used, both uint16 |
| 644 | 64 | Eight records indexed by ID, each with uint16 period, start, length, loop |
| 708 | 256 | Concatenated orders in ID order, one dictionary index per entry |
| 964 | 3248 | Up to 58 distinct eight-row blocks, 56 bytes each |
| 4212 | 12 | Zero padding |

Unused slots and tails are zero. Start and length are in order entries.
The packer and ELF extractor validate bounds, rows and mix headroom.
Always validate before transfer. Use trusted inputs for raw uploads.

## Reproducing the checks

`make d2-scene-test` exercises [generation 4 controls](d2-commands.md#verification).
The compatibility test `make d2-multi-test` compares 4,118,529 stereo frames against generation 2,
including two wraps, then checks a nonzero loop against explicitly
expanded blocks. The RTL probe compares every sample with the C reference.
It runs the first 36,199 frames with the same effect burst in both builds,
then 12,000 frames with short loops, ID changes and playback controls.

On the diagnostic fixture, 64 identical blocks use 188 live bytes
(68 header + 64 order + 56 pattern) instead of 3,584. The reserved
score region and full 32,768-byte transfer stay fixed. Compression
frees pattern capacity within the bank.

| RTL, diagnostic burst | Single | Shared |
| --- | ---: | ---: |
| Code and BSS in bytes | 4024 | 4312 |
| FAST mean cycles per frame | 258.982 | 259.004 |
| FAST maximum on row frames | 509 | 591 |
| Consecutive frames over 562 cycles | 0 | 1 |
| Minimum FIFO level before pop at 27 MHz | 5 | 5 |

FAST excludes FIFO waits. Row maxima cover intervals ending at frames
4,022 through 36,198 in steps of 4,022, including the first block change.
They exclude startup. These are observed maxima for this trace, not a
worst-case guarantee. The 27 MHz simulation reported no FIFO fault.

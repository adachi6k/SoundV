# External dependencies and asset sources

English · [日本語](THIRD_PARTY.ja.md)

SoundV is licensed under [Apache-2.0](LICENSE). The following notes identify
the sources used by each build. External checkouts, transformed RTL, FPGA
images, and recordings are excluded from Git.

## Standalone SoundV

**[Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0) is the only external RTL dependency.**
The [pinned commit](rtl/lm.env) supplies the unmodified
[LM Small source list](https://github.com/adachi6k/goma-lm/blob/v0.1.0/target/small/rtl.f),
including its local memory adapter. The CPU includes `src/rf_2r1w.sv`.
These sources use [Apache-2.0](https://github.com/adachi6k/goma-lm/blob/v0.1.0/LICENSE).
The earlier MIT multiport RAM, PULP debug logic, JTAG, VDP and HDMI are
outside the standalone core. SoundV ships SystemVerilog sources. The build
fetches Goma LM separately and checks its revision.

[Morty 0.9.0](https://github.com/pulp-platform/morty) is a build tool for
the single-file release. That file embeds the pinned LM Small sources with
expanded includes and renamed internal symbols under Apache-2.0.

| Task | External RTL needed |
|---|---|
| Host tests and WAV preview (`make check game-demo`) | None |
| Core simulation (`make rtl-test`) | Goma LM only |
| Audio profiling, game simulation, and core area (`make audio-test game-test audio-area`) | Goma LM only |
| Reference CPU comparison (`make bench synth`) | Goma LM v0.1.0 including its bundled PULP debug package |
| ScreenV co-simulation (`make screen-test`) | SoundV core plus ScreenV, its LM with PULP debug types, and V9968_Cartridge |

If you redistribute SoundV with Goma LM, include the applicable licenses
and notices from both projects. Board artifacts require a separate
dependency review.

## Optional benchmarks and board demos
The optional `make ram-test` target uses the GW1N `prim_sim.v` simulation library
from a local Gowin installation under its vendor terms. SoundV does not
redistribute this library.

Historical CPU comparison scripts in `bench/legacy/` require an explicit
development checkout at `e6b08e2` with its original MIT multiport RAM.
For the v0.1.0 OBI and JTAG sources, see the [upstream notices](https://github.com/adachi6k/goma-lm/blob/v0.1.0/OBI.md).


| Source | Use and notices |
|---|---|
| [PULP riscv-dbg](https://github.com/pulp-platform/riscv-dbg) | LM's reference OBI wrapper and ScreenV simulation use debug types from `src/dm_pkg.sv`. Solderpad Hardware License 0.51, ETH Zurich and University of Bologna. |
| [ScreenV](https://github.com/adachi6k/ScreenV) | Co-simulation at `2d9af31`, 138K board definitions, and the game host. The separate hardware distribution lists Apache-2.0. Check its LICENSE, THIRD_PARTY.md, and file headers. |
| [V9968_Cartridge](https://github.com/hra1129/V9968_Cartridge/tree/df8a0f1cc4d410968a1e6298f0ee2464521c9f4c) | VDP, Geo3D, and HDMI. The root lists MIT. Geo3D includes an MIT notice from Alex Monks. See the VDP exceptions below. |
| J-7SYSTEM WORKS LIMITED | `hdmi_tx_gw_patched.vhd` in the above tree carries an MIT notice, Copyright (c) 2022 J-7SYSTEM WORKS LIMITED. Review HDMI rights separately. |

The board build uses `vdp_command.v`, `vdp_timing_control_ssg.v`, and
`vdp_color_palette.v` with individual upstream headers. Before distributing
board artifacts, review those headers and the ScreenV distribution's
`docs/notices/VDP-header.txt` for attribution and written permission
conditions for commercial use.

## Software and assets

- The [MP4](docs/audio/demo.mp4) and [MP3](docs/audio/demo.mp3) previews are FFmpeg encodes of the C reference
  output using the project’s [score](bench/ridge/score.py) and [sound bank](bench/game/bank.c).
  The video and poster use Pillow, NumPy and locally installed DejaVu fonts.
- FM Recital uses the 1894 Minuet edition and the John Stark edition of
  Maple Leaf Rag. See the [score sources and arrangement notes](docs/recital.md#楽譜の出典).
  External recordings are excluded.
- Gowin EDA, FTDI D2XX, FFmpeg, and other tool binaries are installed separately.
  See the [build guide](docs/build.md).

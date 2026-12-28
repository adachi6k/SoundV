# External dependencies and asset sources

English · [日本語](THIRD_PARTY.ja.md)

SoundV is licensed under [Apache-2.0](LICENSE). The following notes identify
the sources used by each build. External checkouts, transformed RTL, FPGA
images, and recordings are excluded from Git.

## Standalone SoundV

**[Goma LM](https://github.com/adachi6k/goma-lm/tree/588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b)
is the only external RTL dependency.** The [standalone build](rtl/README.md)
uses the direct CPU from a plain checkout under the
[public LM license](https://github.com/adachi6k/goma-lm/blob/588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b/LICENSE)
(Apache-2.0). SoundV supplies local port types and generates modified
decoder and CSR copies in the build directory.

The original `small4` measurements and OBI comparison use a separate
development tree (`e6b08e2`). That tree includes FPGA-specific files,
including multiport RAM and Gowin JTAG sources with MIT notices.

| Task | External RTL needed |
|---|---|
| Host tests and WAV preview (`make check game-demo`) | None |
| Core simulation and Verilog export (`make rtl-test rtl-export`) | Goma LM only |
| Audio profiling, game simulation, and core area (`make audio-test game-test audio-area`) | Goma LM only |
| Reference CPU comparison (`make bench synth`) | Development LM plus the PULP debug package |
| ScreenV co-simulation (`make screen-test`) | SoundV core plus ScreenV, its LM with PULP debug types, and V9968_Cartridge |

## Optional benchmarks and board demos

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

- The repository includes generation code for the music, waveforms, and
  artwork used in 蒼天の稜線 and Starfall Pass.
- FM Recital uses the 1894 Minuet edition and the John Stark edition of
  Maple Leaf Rag. See the [score sources and arrangement notes](docs/recital.md#楽譜の出典).
  External recordings are excluded.
- Gowin EDA, FTDI D2XX, FFmpeg, and other tool binaries are installed separately.
  See the [build guide](docs/build.md).

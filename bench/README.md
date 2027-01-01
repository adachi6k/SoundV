# Optional benchmark and board dependencies

[Standalone IP and media sources](../THIRD_PARTY.md) · [Build guide](../docs/build.md)

The directory name `bench/screenv/` also covers standalone audio fixtures.
`make audio-test`, `make game-test` and `make audio-area` use only Goma LM
Small as external RTL. The [standard firmware](../docs/standard.md) uses the same dependency. Its music demo and the [diagnostic fixtures](../docs/d2-audit.md) have separate inputs. The table lists extra inputs for other targets.

| Target | Additional inputs |
|---|---|
| `make bench`, `make synth` | The reference OBI CPU uses [PULP debug types](https://github.com/adachi6k/goma-lm/blob/v0.2.1/vendor/pulp-platform/riscv-dbg/src/dm_pkg.sv) bundled with Goma LM. The file credits ETH Zurich and the University of Bologna under Solderpad Hardware License 0.51. |
| Historical [CPU variants](legacy/files.sh) | The development LM checkout at `e6b08e2` includes the earlier MIT multiport RAM. |
| `make ram-test` | Gowin's GW1N `prim_sim.v` from a local installation, used under its vendor terms. |
| `make screen-test` | The private ScreenV co-simulation checkout at `2d9af31`, its own LM and PULP debug types, and V9968_Cartridge. |
| HDMI tests and TangConsole builds | The HDMI transmitter from V9968_Cartridge. The 138K diagnostic builds also use board files from a separate ScreenV distribution. |
| `make loader-inputs` | The 138K board inputs and the [MIT-licensed JTAG bridge](https://github.com/adachi6k/goma-lm/tree/v0.2.1/target/fpga_common/jtag) from Goma LM. |

## Board source notices

- [Goma LM’s upstream notices](https://github.com/adachi6k/goma-lm/blob/v0.2.1/OBI.md)
  cover the reference OBI wrapper, PULP files and JTAG bridge.
- Starfall Pass and its game host live in ScreenV. The ScreenV hardware
  distribution lists Apache-2.0. Check the license and notices for the
  particular version used in a board build.
- [V9968_Cartridge](https://github.com/hra1129/V9968_Cartridge/tree/df8a0f1cc4d410968a1e6298f0ee2464521c9f4c)
  lists MIT at the root. Geo3D carries Alex Monks’ MIT notice.
  The HDMI source `hdmi_tx_gw_patched.vhd` carries an MIT notice,
  Copyright (c) 2022 J-7SYSTEM WORKS LIMITED. Review HDMI rights separately.
- Before distributing board artifacts, check the headers of `vdp_command.v`,
  `vdp_timing_control_ssg.v` and `vdp_color_palette.v` and the ScreenV
  distribution’s `docs/notices/VDP-header.txt` for attribution and
  written permission conditions for commercial use.

External checkouts, vendor tools, FTDI D2XX, FPGA bitstreams and hardware
captures are not bundled with SoundV.

# SoundV standalone 27 MHz kit

This package contains a clock-specific SoundV core and game firmware.
No Goma LM or ScreenV checkout is needed. Use an extraction path without spaces.

With Yosys 0.70+post targeting GW1N, this 27 MHz Verilog used 4,353 LUTs,
1,878 FFs, 73 RAM16SDP4 cells, 8 SP blocks and 4 MULT18X18 cells. The
corresponding SystemVerilog used 4,046 LUTs. Check RAM inference and timing
with your own FPGA tools.

## Test the package

With GCC 13, GNU Make 4.3 and Verilator 5.020 on Ubuntu 24.04, run the following
in the extracted directory.

```sh
sudo apt-get install -y build-essential verilator
sha256sum -c SHA256SUMS
make check
```

The test loads the firmware, waits for valid silence, starts music and
checks recovery. The first nonzero frame is L = −814 and R = −730.

## Connect the core

Add only `soundv.v` to your project and drive `soundv` with 27 MHz.
For the example bus wrapper, also add `top.sv` and define `SOUNDV_EXPORTED`.
Assert synchronous active-high reset at power-up. The wrapper uses
aligned writes in a 32-byte window at `0x10000200` and reads status at +4.
Capture signed 16-bit left and right together on every valid pulse.
The output is 48 kHz with no backpressure. Supply your own audio transport
and clock-domain crossing.

Compile `player.c` on the host. Read `game.bin` into an aligned array of
3,536 little-endian 32-bit words and call `play_game(&board_io, game, game, &log)`
with a `game_log log`. This pads RAM with 560 zeros and checks fault before
start. Keep the original image available for recovery. Check the return value
and `log.count`. A second failure stops the processor. The caller is responsible
for bus timeouts and ongoing fault monitoring.

## Sources and notices

[SoundV](https://github.com/adachi6k/SoundV) supplies the peripheral, firmware,
host code and tests under Apache-2.0 (LICENSE).
[Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small)
supplies the LM Small CPU under Apache-2.0 (LICENSE.goma-lm).
Upstream RTL is used unchanged. The generated Verilog combines the two
designs and fixes the clock parameter. The example also supports the
parameterized source build when the export define is omitted.

See manifest.json for exact commits, tools, transformation and rebuild commands.
Run those commands from the specified SoundV revision. Keep the licenses
and this document with the core. The package excludes the historical
multiport RAM, debug and JTAG implementations, ScreenV, VDP, HDMI, board
files, FPGA bitstreams and external recordings.

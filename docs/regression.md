# Regression checks

The standalone CI job runs on pushes and pull requests without external RTL.
`make check` includes the [host callback tests](../tests/test_host.c).
The RTL job runs on pull requests and manual dispatch. Every RTL step must
pass for that job to succeed. To enforce this at merge time, require the
`rtl` status check in the repository rules.

CI and local runs use [Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small)
without submodules or private credentials. The [dependency pin](../rtl/lm.env)
records the tag and the commit it resolves to. Setup rejects a different
revision. The Verilator and Yosys paths both consume the same upstream
`target/small/rtl.f`.

## Reproduce locally

Start with a clean SoundV tree. Install the [RTL tools](../rtl/README.md)
and [game firmware tools](../README.md#build-the-game-firmware).
Use `make lm` or set `LM` to a checkout of the pinned commit.

```sh
make check
make lm
make pr-test
```

The PR target runs `rtl-test` at 50 MHz and `boot-test`, `game-test` and `example-test` at
27 MHz. The game test compares command order and PCM against the C reference.
Inspect `build/pr-test.log` for the LM revision, target selection, tool versions,
clock settings and results.

## Before each release

Install the Yosys tools in the [RTL guide](../rtl/README.md#export-a-single-verilog-module)
and run the following in the same clean checkout.

```sh
make release-test
```

This rebuilds the game and exports Verilog with `CLOCK_KHZ=27000`.
The only HDL input to the release test is `build/rtl/soundv.v`.
The [public-pin test](../tests/boot.cpp) checks CONTROL stop, silent startup,
warm restart, reload, both PCM channels against the host preview, 562/563
clock spacing, and error recovery. A missing sample stream fails the test.
Keep `build/release-test.log` with the results and image hashes. This is
a simulation check. Board timing and physical audio capture require separate
verification.

## Package verification

`make package` runs the release checks in a fresh archive of the current
SoundV commit. It extracts the ZIP into a second directory, checks each
payload against `SHA256SUMS`, and runs the bundled host and PCM test
against the exported Verilog. The final ZIP is copied to `build/` only
after all checks pass. Inspect `manifest.json` for provenance.

## Goma LM v0.1.0 verification

The public tag now resolves to `ccb74db4c8518eaacdc5a72e49b2a1da01ab1675`.
The measurements below used the original tag at
`cbac437fadbc44829a045ae73e03737960669455`. We compared both checkouts.
All of `src/`, the Small RTL file list, its design sources and the license
are byte-identical. Only documentation and upstream test files changed.
If setup rejects an older cached checkout, preserve it by moving
`build/goma-lm` to an unused backup path and rerun `make lm`.
We used Verilator 5.020, RISC-V GCC 13.2, slang with Yosys 0.54+15,
and Yosys 0.70+post.

| Test | Observed result |
|---|---|
| Game at 27 MHz | 20 commands in order and 35,552 frames matching the C model |
| [Minimal host](../examples/minimal/README.md) | First nonzero frame L = −814 and R = −730 after upload, warm restart, and recovery |
| Exported Verilog | Silent boot, stereo reference, 562/563-clock timing, stop, reload and fault recovery passed |
| `make test-small4` | 512 register checks plus trap and minimal CSR tests passed |

### GW1N synthesis

Use `make audio-test audio-area` for the workload and peripheral measurements,
and `make small4` for the CPU alone. These are Yosys `synth_gowin` cell counts.
The LUT total sums LUT1 through LUT4. ALUs and distributed RAM are separate.

| v0.1.0 scope | LUT1 | LUT2 | LUT3 | LUT4 | Total | FF | ALU | MULT18X18 | RAM16SDP4 | SP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LM Small CPU | 289 | 504 | 1,318 | 1,822 | 3,933 | 1,755 | 364 | 4 | 57 | 0 |
| SoundV with peripherals | 335 | 526 | 1,547 | 1,834 | 4,242 | 1,866 | 439 | 4 | 73 | 8 |

The previous public core (`588aa15`) used 9,906 LUTs with peripherals.
The historical development prototype used 4,098 LUTs. Neither result is
a measurement of v0.1.0. Placement, timing and hardware playback for this
release remain unverified. The optional `make bench synth` targets use
the standard OBI CPU for comparison.

### GW1N mapped RAM test (#8)

Run `make lm` and `make ram-test` with the synthesis tools above, Icarus
Verilog 12.0 and the GW1N simulation library from a local Gowin installation.
Override the path with `make ram-test GOWIN_SIM=/path/to/gw1n/prim_sim.v`.
The library (header version 1.9.20 here) stays outside SoundV.

The target runs `make audio-area` and checks the actual `soundv` netlist in
`build/screen/sound.json`. The four range warnings at `brams_map.v:114`
come from expanding a four-bit input to the 32-bit SP port. Each of the
eight 4096 × 4 SP blocks uses DI[3:0] and DO[3:0]. The out-of-range input
bits are above bit 3. No logic consumes the upper outputs. Each byte
enable controls two blocks sharing the same 12 address bits.

Icarus runs the entire mapped netlist at a simulated 50 MHz. The host
uploads a stackless RV32I diagnostic in place of the game. It overwrites
the reset vector after leaving it. Reload the image before restarting.
The diagnostic writes distinct words at offsets 0x0000, 0x1ffc, 0x2000
and 0x3ffc, then updates each byte and each aligned halfword in turn.
The testbench checks all 32 bits after every store through the public PCM
output. Four final reads check that the restored words remain distinct.
This checks functional mapping without placement, timing or board I/O.

With Goma LM v0.1.0, all 32 responses matched at 750.94 µs simulated
time, including the untouched bytes. Rebuilding from synthesis reproduced
the result. The four warnings remain in the synthesis log.

### Full game loops at 27 MHz (#7)

Run `make lm` and `make game-long-test` with the same tools as the PR job.
Allow about 35 minutes on the tested Ryzen 7 5700X. The default
`make game-test` retains the short 20-command sequence. Both use the
unmodified game image, the RTL sample timer and the host C reference.

The long test plays each track for its entire row count times its ticks
per row, plus 2,048 frames. At frame offsets 128, 256, 128 frames before
the wrap and at the wrap, the host writes four commands in consecutive
clocks (effect 1, volume 176, voice 2, volume 224). The second burst
retriggers the effect before it finishes. The host requests a fade with
argument 4 at 256 frames past the wrap, then switches to the next track
after the fade. Each command is checked at the actual firmware read.
The reference advances at PCM writes and each output must match the oldest
queued stereo word. FIFO occupancy counts writes minus outputs after each
clock from the playing flag onward. A sticky fault fails the test.

| Verilator 5.020, Goma LM v0.1.0 | Short | Full loops |
|---|---:|---:|
| Clocks after CONTROL start | 20,000,000 | 2,853,504,000 |
| Simulated seconds | 0.741 | 105.685 |
| Commands consumed in order | 20/20 | 36/36 |
| Stereo frames matching C | 35,552 | 5,072,893 |
| Minimum FIFO occupancy (capacity 8) | 4 | 4 |
| Underruns | 0 | 0 |
| Intervals of 562 clocks | 17,776 | 2,536,446 |
| Intervals of 563 clocks | 17,775 | 2,536,446 |

Fades were consumed after 4,608,261 and 461,056 generated frames from
each PLAY, past the respective loop lengths of 4,608,000 and 460,800.
These results cover the specified command schedule and game firmware.
They do not establish a bound for arbitrary sustained command traffic.

Tested `game.bin` SHA-256 was
`ae0902a884e71b80a18eec727c95583e3a524d95601107a84fd7823808e4758d`.

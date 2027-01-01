# Regression checks

## Standard firmware

Use the [standard guide](standard.md) for prerequisites. From a clean
checkout, run `make demo`, `make lm` and `make standard-image`.
Use `make standard-example-test` for the generation 4 host example,
`make standard-package-example-test` with Morty for single-file RTL
and `make standard-audit` for the music workload. See the
[standalone comparison](../bench/gowin/README.md) for post-route
utilization, clock constraints and warnings. Keep actual music,
synthetic tests and historical results separate.

## CI and compatibility tests

The standalone CI job runs on pushes and pull requests without external RTL.
It installs FFmpeg for `make d2-preview-test`, which checks generation 3 and 4
reference PCM, bank assembly and [listening copies](d2-preview.md).
The RTL job also runs [the diagnostic timing and PCM audit](d2-audit.md) and
publishes its JSON report as `soundv-d2-audit`.
`make check` includes the [host callback tests](../tests/test_host.c).
The RTL job runs on pull requests, manual dispatch and pushes of `v*` tags.
It runs `make pr-test` and `make package-test`. The `soundv-standard` artifact provides the scene ELF, raw image and music audit JSON.
The `soundv-rtl` Actions
artifact contains the generated `soundv.sv`, `SHA256SUMS` and `COMMIT`.
The RTL job compares the standard ELF and binary before and after the
packaged example rebuild. Assembly sources use stable FILE symbols so
the compiler's temporary filenames do not change the distributed ELF.
Reproduction assumes the same tool versions and build flags.
Attaching a file to a GitHub Release is a separate publication step.
To enforce these checks at merge time, require the `rtl` job in the repository rules.

CI and local runs use [Goma LM v0.2.1](https://github.com/adachi6k/goma-lm/tree/v0.2.1/target/small)
without submodules or private credentials. The [dependency pin](../rtl/lm.env)
records the tag and the commit it resolves to. Setup rejects a different
revision. The Verilator and Yosys paths both consume the same upstream
`target/small/rtl.f`.

Both source and packaged boot tests run at 27 MHz with both RAM sizes
on single-port Small and dual-port Small DSP. [The CPU probe](../tests/cpu.S) checks
MUL, MULH, MULHSU and MULHU, a RAM round trip and PCM word `0x7fffffeb`.
The DSP path also checks SH2ADD, CZERO.EQZ, LXSW, all five selected P
operations and the saturation flag. A simulation monitor requires fetches
concurrent with both a load and a store. Both profiles then run the same
generation 1 game boot, restart, reload and FIFO fault recovery tests.

In the 16 KiB comparison at 50 MHz with Yosys 0.70+post targeting GW1N,
the single-port profile
used 4,184 LUT1–4 and eight SP blocks. The dual-port DSP profile used
5,062 LUT1–4 and eight DPB blocks. Both used four MULT18X18 cells.
These are synthesis counts, not placed timing results.

## Reproduce locally

Start with a clean SoundV tree. Install the [RTL tools](../rtl/README.md)
and [game firmware tools](../examples/minimal/README.md).
Use `make lm` or set `LM` to a checkout of the pinned commit.

```sh
make check
make lm
make pr-test
```

The PR target runs `rtl-test` at 50 MHz and `boot-test`, `game-test` and `example-test` at
27 MHz. The generation 1 game test compares command order and PCM against the C reference.
Inspect `build/pr-test.log` for the LM revision, target selection, tool versions,
clock settings and results.

## Before each release

Use a clean checkout with the tools above, Icarus Verilog, FFmpeg and
[Morty 0.9.0](../README.md#single-file-release) on `PATH`.

```sh
make lm
make release-test
make package-test
```

The package test runs the 50 MHz public-pin test and the 27 MHz game boot
and recovery test against the single file. It also checks for name conflicts
with unprefixed LM Small. For a release, verify `sha256sum -c SHA256SUMS`
inside the extracted CI artifact. Match `COMMIT` to the intended tag, attach
the verified file, and include its SHA-256 and source commit in the release notes.
Before announcing a release, check the asset download and the English
and Japanese README players while signed out. Confirm playback with sound
after unmuting, and check the MP4 and MP3 fallback links.

The `release-test` target runs the host tests, WAV preview, loader tests and the full PR suite
against the same SystemVerilog file list used for integration. The 27 MHz
boot test checks silent startup, PLAY, both PCM channels, 562/563-clock
intervals, stop, warm restart, reload and fault recovery. The minimal
wrapper also checks the first audible left and right samples in order.
Keep `build/release-test.log` with the tool versions and source and
firmware hashes. The long playback, synthesis and mapped RAM checks
below are separate. Board timing and physical audio need hardware tests.

## Goma LM v0.1.1 verification

This section documents previous releases. To reproduce a specific
release, check out its tag in a separate directory and use the
dependency versions and build instructions from that checkout.
For the current hardware use [the standard guide](standard.md).

The [upstream fix](https://github.com/adachi6k/goma-lm/releases/tag/v0.1.1)
adds `(* syn_ramstyle = "rw_check" *)` to the register file. SoundV uses the
2R1W variant. If Gowin folds a read address register into block RAM, a read
following a write to the same address can otherwise return the previous value.
The standalone test rejects an LM copy missing this attribute. Packaging checks
the expanded array declaration again before replacing `soundv.sv`.

If setup rejects an older cached checkout, preserve it by moving
`build/goma-lm` to an unused backup path and rerun `make lm`.
We used Verilator 5.020, RISC-V GCC 13.2, slang with Yosys 0.54+15,
and Yosys 0.70+post.

| Test | Observed result |
|---|---|
| Game at 27 MHz | 20 commands in order and 35,552 frames matching the C model |
| [Minimal host](../examples/minimal/README.md) | First nonzero frame L = −814 and R = −730 after upload, warm restart, and recovery |
| SystemVerilog boot test | Silent boot, stereo reference, 562/563-clock timing, stop, reload and fault recovery passed |
| `make test-small4` | 512 register checks plus trap and minimal CSR tests passed |

### Gowin synthesis

Gowin Education V1.9.11.03 synthesized both the LM Small file list and the
Morty package for GW5AST-LV138PG484AC1/I0 revision C with top `soundv`
and default clock parameter. We used SystemVerilog 2017 and synthesis only.
To check the package, run `gw_sh` on this Tcl script in `build/release/`
after `make package`.

```tcl
set_device GW5AST-LV138PG484AC1/I0 -device_version C
add_file -type verilog soundv.sv
set_option -top_module soundv
set_option -verilog_std sysv2017
run syn
```

Keep `rw_check` in native Gowin builds. Synthesis alone does not verify
post-route timing or hardware read-after-write behavior.

### GW1N synthesis

Yosys 0.70+post treats `rw_check` as an unsupported RAM implementation.
[The benchmark script](../bench/rtl.sh) removes only this attribute value
from the in-memory design before `synth_gowin`. This leaves the source
and packaged SystemVerilog intact. The following counts use this Yosys flow.

Install the [synthesis tools](../rtl/README.md#optional-gw1n-synthesis).
Run `make audio-area CLOCK_KHZ=27000` for the game clock setting or
`make audio-area` for the default 50 MHz setting. In the v0.1.1 checkout
each run replaces `build/screen/synth.log`. Current Small DSP builds
use `build/screen-32/synth.log` by default. Both measurements were reproduced with LM
`cefb024`. Use `make audio-test` for workloads and `make small4` for
the CPU alone. These are Yosys `synth_gowin` cell counts.
The LUT total sums LUT1 through LUT4. ALUs and distributed RAM are separate.

| Build and timer setting | LUT1 | LUT2 | LUT3 | LUT4 | Total | FF | ALU | MULT18X18 | RAM16SDP4 | SP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LM Small CPU | 289 | 504 | 1,318 | 1,822 | 3,933 | 1,755 | 364 | 4 | 57 | 0 |
| Prototype `5ec3600`, 27 MHz | 466 | 535 | 1,489 | 1,982 | 4,472 | 1,867 | 441 | 4 | 73 | 8 |
| Prototype `5ec3600`, 50 MHz | 457 | 730 | 1,570 | 2,034 | 4,791 | 1,866 | 439 | 4 | 73 | 8 |
| SoundV v0.1.1, 27 MHz | 262 | 489 | 1,501 | 1,794 | 4,046 | 1,867 | 441 | 4 | 73 | 8 |
| SoundV v0.1.1, 50 MHz | 335 | 526 | 1,547 | 1,834 | 4,242 | 1,866 | 439 | 4 | 73 | 8 |

Both SoundV builds include the CPU and peripherals. At each setting the
separate sources and the Morty 0.9.0 package gave the same counts for the
same revision. The [v0.1.1 release](https://github.com/adachi6k/SoundV/releases/tag/v0.1.1)
uses `core dsp`. The earlier prototype at `5ec3600` used `core u_lm`. Code that references an
internal instance must account for this change. The public ports are unchanged.

A controlled rebuild changing only the instance name reproduced the difference.
With slang in Yosys 0.54+15 (`cd71f190c`) and Yosys 0.70+post (`0c11ea098`),
`dsp` and the former `dut` both yielded 4,046 / 4,242 LUTs. For comparison,
`cpu` yielded 4,244 / 4,092 and `lm_core` yielded 4,185 / 4,206.
We chose `dsp` for the lowest observed 27 MHz count and a reduction at
50 MHz relative to the prototype. Mapping is sensitive to naming. Repeat the
measurement for your own tools and top level.

To check the package separately, run `make package` for the revision under
test and use the same [synthesis tools](../rtl/README.md#optional-gw1n-synthesis).

```sh
for k in 27000 50000; do
  "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top soundv --single-unit --allow-use-before-declare -G CLOCK_KHZ=$k -DSYNTHESIS build/release/soundv.sv; write_rtlil build/release/$k.il"
  yosys -p "read_rtlil build/release/$k.il; setattr -unset syn_ramstyle a:syn_ramstyle=rw_check; synth_gowin -top soundv -json build/release/$k.json; stat"
done
```

The previous public core (`588aa15`) used 9,906 LUTs with peripherals.
The historical development prototype used 4,098 LUTs. Neither result is
a measurement of v0.1.1. Placement, timing and hardware playback for this
release remain unverified. The optional `make bench synth` targets use
the standard OBI CPU for comparison.

## GW1N mapped RAM test (#8)

Run `make lm` and `make ram-test` with the synthesis tools above, Icarus
Verilog 12.0 and the GW1N simulation library from a local Gowin installation.
Override the path with `make ram-test GOWIN_SIM=/path/to/gw1n/prim_sim.v`.
The library (header version 1.9.20 here) stays outside SoundV.

For a like-for-like dual-port run at 27 MHz use

```sh
make ram-test CLOCK_KHZ=27000 RAM_KIB=16
make ram-test CLOCK_KHZ=27000 RAM_KIB=32
```

The default timer setting without an override is 50 MHz. Add
`SMALL_DSP=0` to select the shared-port CPU. The checker requires
8 × 4096 × 4 or 16 × 8192 × 2 blocks, four independent byte enables,
one common address per port, and no unused high output bits feeding logic.
The second DPB port is read-only. The source and package tests separately
check one-cycle responses, host ownership, reset, full upload and overflow,
execution in the upper half, illegal accesses and fetch/store collisions.
For 32 KiB they also distinguish equal offsets in opposite 16 KiB halves.
Goma LM v0.2.1 limits store forwarding to the lower 16 KiB. The upper
range is covered by the RAM tests without changing the upstream mask.

Icarus runs the entire mapped netlist. The host uploads a stackless RV32I
diagnostic. Reload before restarting because it overwrites its reset vector.
It checks the first and last word of each half (offsets 0, 0x1ffc, 0x2000
and 0x3ffc for 16 KiB or 0, 0x3ffc, 0x4000 and 0x7ffc for 32 KiB).
Each location gets a word store, four byte stores and two halfword stores.
The testbench checks all 32 bits after every store through the public PCM
output. Four final reads check that the restored words remain distinct.
This checks functional mapping without placement, timing or board I/O.

With Goma LM v0.1.0, all 32 responses matched at 750.94 µs simulated
time, including the untouched bytes. Rebuilding from synthesis reproduced
the result. The four warnings remain in the synthesis log.

## Full game loops at 27 MHz (#7)

This test uses the original generation 1 game and a 16 KiB configuration.
The numbers below describe an earlier Goma LM v0.1.0 run. They do not
measure the current standard demo.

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

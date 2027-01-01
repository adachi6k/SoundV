# Compare the standalone IP on GW5AST-138 Rev C

Use a clean SoundV checkout including tag `v0.1.1`. The [comparison](compare.sh)
builds the old and current packages separately. Each uses its own pinned
Goma LM checkout. It requires Linux, Git, Make, Python 3, a C11 compiler, Verilator,
Morty 0.9.0 and Gowin Education 1.9.11.03. Install Morty as described
in the [release instructions](../../README.md#single-file-release),
including the RV32 GCC and binutils packages. Also follow the
[verification setup](../../README.md#verification) before running the
release suite. Its loader test uses Icarus Verilog (`iverilog` and `vvp`).
On Ubuntu 24.04 install it with `sudo apt-get install -y iverilog`.

```sh
export MORTY="$PWD/build/morty"
export GW_SH=/opt/gowin_edu/IDE/bin/gw_sh
make lm release-test
make package-test
bash bench/gowin/compare.sh
```

Use `LM` and `LM_OLD` for existing absolute paths to the current and
v0.1.1 LM checkouts. Omit them to let setup fetch each pin. Routes run
serially by default. Set `PARALLEL=1` to run five independent jobs when
memory and tool availability permit. This flow never invokes a programmer.

## Measurement scope

The shell shifts stimulus into registered inputs and captures all outputs.
It uses `CLOCK_KHZ=27000`, a 37.037 ns clock, part GW5AST-LV138PG484AC1/I0 C,
GowinSynthesis, timing-driven placement and routing options 2 and 2, and
no resource replication. Compare the shell-inclusive counts across the
five runs. The default bare IP clock parameter is 50,000 kHz. Override
it with the actual clock frequency in the integrating design.

| Run | CPU | RAM | Use |
| --- | --- | ---: | --- |
| old | v0.1.1 Small, shared port | 16 KiB | Historical baseline only |
| small16 | Small, shared port | 16 KiB | Compare the CPU and wrapper revision with old |
| dsp16 | Small DSP, dual port | 16 KiB | Explicit compatibility profile |
| dsp32 | Small DSP, dual port | 32 KiB | Explicit standard parameters |
| default32 | Small DSP, dual port | 32 KiB | Set only the clock, compare with dsp32 |

Check the generated `summary.json` and per-profile `gw.log` and
`impl/pnr/shell_tr_content.html` in the printed comparison directory.
The parser requires the same Gowin version, clock and implementation
inputs for every profile except the selected CPU and capacity. It checks
report hashes, setup and hold violations, worst slacks and estimated Fmax.
LUT counts exclude ALUs and ROM16. FF includes logic and I/O flip-flops.
Inspect warning counts and details even if the checks pass. PR1014 flags
generic clock routing. Re-evaluate clock placement and skew in the
integrated project.

Only the CPU clock is constrained. The external stimulus and capture
ports have no input or output delay constraints. The standard report
does not give an unconstrained-path count, so the JSON records null.
Zero violations applies only to analyzed paths. The shell cannot certify
board I/O timing, hardware playback, or the maximum operating clock.

## Post-route comparison

These measurements use the v0.1.1 package rebuilt with Goma LM v0.1.1
and the current package with Goma LM v0.2.1. The script checks the rebuilt baseline against its pinned SHA-256.
The SHA-256 of the current package for these measurements is
`bba396298e04ed6f0ed17f04fa6198901f6c855303ffd45fd55df8b81e129130`.
Each row represents one run with the settings above.

| Run | Logic | LUT | FF | BSRAM | DSP | Fmax MHz | Setup ns | Hold ns | Analyzed paths |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| old | 4513 | 3843 | 1815 | 12 | 4 | 50.141 | +17.094 | +0.191 | 4897 |
| small16 | 4510 | 3837 | 1815 | 12 | 4 | 50.361 | +17.180 | +0.175 | 4750 |
| dsp16 | 5574 | 4831 | 1853 | 12 | 4 | 47.334 | +15.911 | +0.189 | 4996 |
| dsp32 | 5374 | 4628 | 1854 | 20 | 4 | 50.073 | +17.066 | +0.189 | 5248 |
| default32 | 5374 | 4628 | 1854 | 20 | 4 | 50.073 | +17.066 | +0.189 | 5248 |

All five runs met setup and hold at 27 MHz. Moving from dsp16 to dsp32
used eight additional BSRAM blocks with the same DSP count. Logic and
Fmax can change with placement and memory mapping.

Each run reported EX2598 (mixed assignments, 3), EX3780 (initial values,
2), EX3791 (width truncation, 7) and PR1014 (clock routing, 1).
NL0002 counts for optimized-away instances were 43, 45, 41, 41 and 41 in
table order. Review the log for the affected nets when changing RTL.

## Integration archive

The script writes a local ZIP named after the candidate commit, expands
it in a fresh directory and checks its exact contents and hashes.
It lints the extracted RTL and compiles the extracted host headers with
both RAM sizes. Use the matching source checkout for linked build scripts.
The archive contains one synthesis input, `soundv.sv`. It also includes
the Apache license, third-party notes, source and dependency revisions,
C headers, integration guides and post-route summary. Keep those files
with the IP. The standard demo firmware is included as `soundv.elf` and
`soundv.bin`. Board projects, JTAG, video and measurement bitstreams
are outside this archive. No GitHub Release is created.

After extracting, run `sha256sum -c SHA256SUMS`, match `COMMIT` against
the intended SoundV checkout and verify the LM pin in `rtl/lm.env`.
Regenerate with `make lm package` using Morty 0.9.0 at that checkout.
Morty expands SYNTHESIS sources and prefixes internal names. Compare the
regenerated `build/release/soundv.sv` byte for byte against the archive.
A single-file package already contains the CPU.

| Firmware | Minimum selected IP | Transfer | Host |
| --- | --- | ---: | --- |
| game16 | Current Small or Small DSP, 16 KiB | 4,096 words | `game_audio.h` |
| game32 | Current Small or Small DSP, 32 KiB | 8,192 words | `game_audio.h` |
| Standard scene firmware | Small DSP, 32 KiB | 8,192 words | `soundv.h` |

The matrix describes compatibility. The five timing runs omit Small
with 32 KiB. See the [ELF profiles](../../docs/image.md) and
[command contract](../../docs/d2-commands.md) for exact generations.
For 16 KiB, select `SV_RAM_KIB=16` on the host and `RAM_KIB=16` in RTL. Both DSP ports access the
same RAM in one cycle. The stopped CPU gives the host exclusive upload
access. Never write to an instruction fetch address during execution.
Follow the [RAM wiring](../../rtl/README.md#ram-sizing) and
[bounded recovery](../../rtl/README.md#host-recovery) procedures. On a
fault, record status and upload count, stop, reload the entire verified
image including padding, restart and check playback before sending commands.
The memory-mapped interface provides no image readback.

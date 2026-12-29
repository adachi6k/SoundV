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

The public tag resolves to `cbac437fadbc44829a045ae73e03737960669455`.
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

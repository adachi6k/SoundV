# Regression checks

The standalone CI job runs on pushes and pull requests without external RTL.
`make check` includes the [host callback tests](../tests/test_host.c).
The RTL job runs on pull requests and manual dispatch. Every RTL step must
pass for that job to succeed. To enforce this at merge time, require the
`rtl` status check in the repository rules.

CI checks out [public Goma LM](https://github.com/adachi6k/goma-lm) without
submodules or a cross-repository secret. The original FPGA development
revision `e6b08e2` is absent from the public repository. The same targets
also accept its full SHA (`e6b08e2d8c3649cf53d6c80e40653d187ee7a7d1`) for
local reproduction of the original small4 measurements.

## Reproduce locally

Use a fresh SoundV tree and follow the [tool setup](../rtl/README.md).
The following checks use public LM commit `588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b`
without submodules. Also install the [game firmware tools](../README.md#build-the-game-firmware).
Set `LM` to the checkout's absolute path.

```sh
make check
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

## Local verification for issues #4 and #5

A clean SoundV source tree with an anonymous clone of public Goma LM
`588aa15` and no submodules passed the host, loader, PR and release checks.
The tools were Verilator 5.020, RISC-V GCC 13.2, slang with Yosys 0.54+15,
and Yosys 0.70+post. Both public and development LM builds selected
`local_zmmul=no`.

| Test | Observed result |
|---|---|
| Game at 27 MHz | 20 commands in order and 35,552 frames matching the C model |
| [Minimal host](../examples/minimal/README.md) | First nonzero frame L = −814 and R = −730 after upload, warm restart, and recovery |
| Exported Verilog | Silent boot, stereo reference, 562/563-clock timing, stop, reload and fault recovery passed |
| Public LM GW1N synthesis | 751 LUT1 + 1,362 LUT2 + 3,722 LUT3 + 4,071 LUT4 = 9,906 LUTs |
| Original small4 GW1N synthesis | 4,098 LUTs with the board-specific development sources |

Use `make audio-test audio-area` for the workload and area measurements.
The public version keeps LM's general LSU and register file. Do not apply
the small4 figures to this configuration. These are local test results.
The GitHub-hosted workflow, board timing and hardware playback on public
Goma LM have not been verified here.

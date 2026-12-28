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

The PR target runs `rtl-test` at 50 MHz and `boot-test` and `game-test` at
27 MHz. The latter compares command order and PCM against the C reference.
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

# SoundV

[日本語](README.ja.md) · [Listen](#listen-on-your-computer) · [RTL](#integrate-the-rtl) · [Results](#performance-and-area) · [Apache-2.0](LICENSE)

**SoundV is a programmable audio processor for small FPGAs.** Its SystemVerilog
core runs RISC-V firmware. Switch between PCM mixing, PSG and FM synthesis,
or add effects without rebuilding the FPGA bitstream.

**48 kHz stereo · 16-bit PCM · 16 KiB RAM**

![Left and right peaks from the C demo. The mountain track fades out and the town track starts at 8.7 seconds.](docs/images/game-demo.svg)

## Listen on your computer

Run this from the repository root with Make, a C compiler and Python 3.

```sh
make game-demo
```

Play **`build/game/demo.wav`**. Listen for the sword effect at 3 seconds,
the guitar lead at 4.5 seconds and the switch to the town theme at 8.7 seconds.
The C reference renders all 18.9 seconds locally, without FPGA tools or an
LM checkout. Edit [demo.c](bench/game/demo.c) to change the sequence.

<details>
<summary>Get the source and install the host tools on Ubuntu 24.04</summary>

```sh
sudo apt-get update
sudo apt-get install -y git build-essential python3
git clone https://github.com/adachi6k/SoundV.git
cd SoundV
make check game-demo
```

Tested with GCC 13, GNU Make 4.3 and Python 3.12. Use a path without spaces
for the RTL tools. All commands below run from the SoundV root.

</details>

## Integrate the RTL

[Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small)
is the only external RTL dependency. SoundV uses LM Small directly.
No submodules, ScreenV checkout or board tools are required.

### Single-file release

For a host that already uses Goma LM, add only **`build/release/soundv.sv`**
as SystemVerilog and instantiate **`soundv`** as usual. It includes LM Small.
Morty prefixes internal modules and packages with `soundv_` (for example,
`soundv_LM` and `soundv_obi_pkg`). The ports and `CLOCK_KHZ` are unchanged.
Skip step 1 under “Connect your FPGA” when using this file.

To build it with [Morty 0.9.0](https://github.com/pulp-platform/morty/releases/tag/v0.9.0)
on Ubuntu 24.04 x86-64, install the host tools above and run the following.

```sh
sudo apt-get install -y curl verilator
mkdir -p build
curl -fL https://github.com/pulp-platform/morty/releases/download/v0.9.0/morty-ubuntu.22.04-x86_64.tar.gz -o build/morty.tar.gz
echo 'fc4665d329ec18b106825dfbb1d0ccf600d1d052508ba33cec89709448fbb32b  build/morty.tar.gz' | sha256sum -c -
tar -xzf build/morty.tar.gz -C build morty
make package-test MORTY=./build/morty
```

With Morty on `PATH`, run `make package` to generate and lint the file.
`make package-test` also runs the public-pin simulation and checks that the
file compiles alongside unprefixed LM Small.

### Check the first stereo frame

Install the host tools above, then run the [minimal example](examples/minimal/README.md).

```sh
sudo apt-get install -y verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make example-test
```

`make lm` fetches and verifies the [pinned LM revision](rtl/lm.env).
The example builds the firmware, uploads it through the host interface
and checks the first nonzero stereo frame at 27 MHz. Expect
**`First PCM L=-814 R=-730`**. It also tests warm restart and recovery.

### Connect your FPGA

1. Run `make rtl-test` to generate **`build/rtl/soundv.f`** and test the public pins.
   Add the [SystemVerilog sources and compiler settings](rtl/README.md#add-soundv-to-a-project) to your project.
2. Instantiate [soundv](rtl/soundv.sv) with `CLOCK_KHZ` set to the input
   frequency in kHz. The [example wrapper](examples/minimal/top.sv) uses
   `27000` and a 32-byte host window at `0x10000200`.
3. Capture both channels on each `sample_valid` pulse. Each channel is signed.
   The low 16 bits of `sample` carry left and the high 16 bits carry right. There is no
   backpressure. Your design supplies I²S, HDMI or another audio output
   and any clock-domain crossing.

## Build the game firmware

Run `make game` to combine the [audio engine](src/game_audio.c) and
[bank of music, instruments and effects](bench/game/bank.c) into
**`build/game/game.bin`**. The tested image is 14,144 bytes.

The [C host example](examples/minimal/player.c) stops the processor, uploads
the image, pads RAM with zeros and checks for faults before starting it.
The engine boots silently at volume 224. Send `SV_PLAY | 0` (`0x01000000`)
to start the first song. `SV_STOP` stops the music while effects continue.
Writing 0 then 1 to CONTROL restarts the engine and clears its playback
state while keeping the bank in RAM.

- [Game commands and argument ranges](examples/minimal/README.md#game-commands)
- [Host API](src/soundv_host.h) and [fault recovery](rtl/README.md#host-recovery)
- [Write your own firmware](examples/minimal/README.md#write-your-own-firmware)

## Audio specifications

The Goma LM RV32I_Zmmul processor shares 16 KiB of RAM between code,
samples, state and stack. Firmware determines the instruments and voice
counts. The [benchmark firmware](src/synth.c) runs the following together.

| Source | Benchmark configuration |
|---|---|
| PCM | 8 voices sharing one sine table |
| PSG | 3 square waves and 1 noise generator |
| FM | 2 voices with 2 operators each |
| ADPCM | Custom 4-bit decoder |
| Effects | First-order low-pass filter and gain modulation |

### Block diagram

```mermaid
flowchart LR
    host["Host CPU / loader"]
    subgraph sv["SoundV"]
        ram["16 KiB RAM"]
        cmd["Command FIFO<br/>4 words"]
        cpu["Goma LM<br/>RV32I_Zmmul"]
        pcm["Stereo PCM FIFO<br/>8 frames"]
        timer["48 kHz timer"]
        ram <--> cpu
        cmd --> cpu
        cpu --> pcm
        timer --> pcm
    end
    host -->|Firmware| ram
    host -->|Commands| cmd
    pcm -->|PCM + valid| out["External HDMI / I²S"]
```

During playback, LM reads host commands and renders frames into the PCM
FIFO. The sample timer drains that FIFO at 48 kHz. See the
[register map](rtl/README.md#connect-the-host) for the host interface.

## Performance and area

**27 MHz game test.** Both songs looped in RTL simulation. All
**5,072,893 stereo frames** matched the C reference with zero underruns.
The eight-frame FIFO held at least four frames after playback started.
[See the command schedule and measurements](docs/regression.md#full-game-loops-at-27-mhz-7).

**50 MHz benchmark.** The full mix uses different firmware from the game.
At 27 MHz its mean cost exceeds the available 562.5 cycles per frame.

| Workload | Mean cycles/frame | Peak | Load at 50 MHz |
|---|---:|---:|---:|
| 8 PCM voices | 323.00 | 323 | 31.0% |
| PCM + PSG + FM | 495.62 | 505 | 47.6% |
| All sources + effects | 585.33 | 597 | 56.2% |

`make audio-test` measures 1,023 intervals per workload in Verilator,
excluding timer waits. Load uses the mean cost at 48,000 frames/s.

**GW1N synthesis.** These counts include the processor and SoundV peripherals.

| Timer setting | LUT1–4 | FF | ALU | MULT18X18 | RAM16SDP4 | SP |
|---|---:|---:|---:|---:|---:|---:|
| 27 MHz | 4,046 | 1,867 | 441 | 4 | 73 | 8 |
| 50 MHz | 4,242 | 1,866 | 439 | 4 | 73 | 8 |

The timer setting specifies the intended input clock. Placement, timing
and hardware playback remain unverified for this revision.
[Reproduce the synthesis](docs/regression.md#gw1n-synthesis) with
`make audio-area CLOCK_KHZ=27000` or `make audio-area` for 50 MHz.
The provisional 2,000 LUT target, Tang Nano 9K support, dedicated PCM
comparison and RISC-V P extension remain on the [roadmap](docs/roadmap.md).

## Hardware demo

[![A swordsman collecting crystals in Starfall Pass on the TangConsole 138K C](docs/images/starfall-pass.png)](docs/quest.md)

[Starfall Pass](docs/quest.md) on an **earlier TangConsole 138K C prototype**.
ScreenV runs the game and renders the scene. SoundV plays music and effects.
We changed firmware without reprogramming the FPGA. This board demo requires
ScreenV and Gowin tools. The standalone core ships without the board bitstream.

**Known issue.** HDMI capture has repeatedly produced audible noise and
very little stereo separation. The cause remains open. See the
[capture measurements](docs/hdmi-capture.md).

## Verification

Run these commands after installing the host and simulation tools above.

```sh
sudo apt-get install -y iverilog
make release-test
```

The release suite covers the C reference, firmware, loader, standalone
RTL, boot, recovery and host example. To run individual tests, use
`make check`, `make loader-test`, `make boot-test` or `make game-test`.
The [regression guide](docs/regression.md) covers the optional long
playback test and GW1N mapped RAM test.

## Explore the repository

- [rtl/](rtl/README.md) contains the synthesizable core and the LM file list generator.
- [src/](src/) contains the audio code and host API. [examples/](examples/minimal/README.md) shows how to connect them.
- [tests/](tests/) and [bench/](bench/) contain regression tests, measurement tools and board demos.
- [docs/](docs/) includes Japanese guides to the [JTAG loader](docs/loader.md), [ScreenV simulation](docs/screenv-audio.md), [music demo](docs/ridge.md), [FM Recital](docs/recital.md), [benchmarks](docs/build.md) and [LM configuration](docs/compact-lm.md).
- `build/` holds local outputs and hardware captures outside Git.

SoundV is licensed under [Apache-2.0](LICENSE). See [third-party notices](THIRD_PARTY.md)
for external RTL, music sources and board distribution considerations.

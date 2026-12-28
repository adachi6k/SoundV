# SoundV

English · [日本語](README.md)

SoundV is a programmable audio processor for small FPGAs. Fixed-point firmware
running on a Goma LM RISC-V core mixes PCM, synthesizes PSG and FM voices,
decodes ADPCM, and applies effects. The host can load new firmware into
16 KiB of RAM while keeping the same FPGA bitstream.

[![A swordsman collecting crystals in Starfall Pass on the TangConsole 138K C](docs/images/starfall-pass.png)](docs/quest.md)

HDMI capture from [Starfall Pass](docs/quest.md). ScreenV runs the game and
renders the scene. SoundV plays the music and sound effects.

## Listen on your computer

Run these commands from the repository root. This demo needs only a host
C compiler, Make, and Python. We tested it on Ubuntu 24.04 with GCC 13,
GNU Make 4.3, and Python 3.12.

```sh
sudo apt-get update
sudo apt-get install -y build-essential python3
make check
make game-demo
```

Play **`build/game/demo.wav`**. The 18.9-second stereo demo includes a sword
effect, an instrument change, a fade, and a transition from the mountain pass
to the harbor. The C reference implementation renders the audio locally.
Edit [demo.c](bench/game/demo.c) to change the sequence.

`make check` tests the mixer, combined synthesizer, game controls, and bank format.

## Integrate the RTL

Follow the [RTL setup guide](rtl/README.en.md) to prepare Goma LM, Verilator,
and Yosys. Then test the host interface and export a single Verilog file for
a 27 MHz input clock.

```sh
make rtl-test
make rtl-export CLOCK_KHZ=27000
```

Add **`build/rtl/soundv.v`** to your FPGA project and instantiate `soundv`.
The module outputs 48 kHz stereo PCM. Your design provides the audio transport,
such as HDMI or I²S.

## Build the game firmware

After installing the host tools above, run the following commands.

```sh
sudo apt-get install -y gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf iverilog
make game
make loader-test
```

The build combines the [audio engine](src/game_audio.c) and a separate
[bank of music, instruments, and effects](bench/game/bank.c) into
`build/game/game.bin`. The tested RV32I_Zmmul image is 14,144 bytes.
These commands leave the board untouched.

## Hardware results and limits

On the TangConsole 138K C we verified HDMI video and audio, firmware changes
with the same bitstream, and music and effects triggered by gameplay. We have
yet to verify left and right channel separation through the recording path.
The board build requires an external ScreenV distribution and Gowin tools.

The prototype including peripherals used **4,098 LUTs** in GW1N synthesis.
The provisional target is 2,000 LUTs. Tang Nano 9K support, an area comparison
with dedicated PCM hardware, and the RISC-V P extension remain on the roadmap.

## Explore the repository

| Directory | Contents |
|---|---|
| [rtl/](rtl/README.en.md) | Synthesizable processor, LM adapter, and export scripts |
| [src/](src/) | Audio firmware and [host API](src/game_audio.h) |
| [tests/](tests/) | Regression tests |
| [bench/](bench/) | Benchmarks, demos, and board tools |
| [docs/](docs/) | Specifications and measurements, primarily in Japanese |
| `build/` | Local outputs and hardware captures, excluded from Git |

Further reading in Japanese includes the [game commands](docs/game-audio.md),
[JTAG loader](docs/loader.md), [ScreenV co-simulation](docs/screenv-audio.md),
[music demo](docs/ridge.md), [FM Recital](docs/recital.md),
[benchmark instructions](docs/build.md), [compact LM design](docs/compact-lm.md),
and [roadmap](docs/roadmap.md).

SoundV is licensed under [Apache-2.0](LICENSE). See [third-party notices](THIRD_PARTY.md)
for external RTL, score sources, and board distribution considerations.

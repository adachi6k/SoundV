# SoundV

English · [日本語](README.ja.md)

SoundV is a programmable audio processor for small FPGAs. Fixed-point firmware
running on a Goma LM RISC-V core mixes PCM, synthesizes PSG and FM voices,
decodes ADPCM, and applies effects. The host can load new firmware into
16 KiB of RAM while keeping the same FPGA bitstream.

| Start here | What you need |
|---|---|
| [Listen on a PC](#listen-on-your-computer) | Host C compiler and Python |
| [Run game.bin and capture your first stereo frame](examples/minimal/README.md) | Public Goma LM, Verilator and a RISC-V toolchain |
| [Write your own firmware](examples/minimal/README.md#write-your-own-firmware) | Audio CPU memory map and sample loop |
| [Verify a build](docs/regression.md) | PR checks and the exported Verilog test |

## Audio specifications

| Feature | SoundV |
|---|---|
| Output | 48 kHz stereo, signed 16-bit PCM per channel |
| Processor | Goma LM configured for RV32I_Zmmul |
| Memory | 16 KiB shared by firmware, sample data, state, and stack |
| PCM | 8 voices using a shared sine table in the benchmark |
| PSG and FM | 3 square-wave voices, 1 noise generator, 2 two-operator FM voices |
| ADPCM and effects | Custom 4-bit decoder, first-order low-pass filter, gain modulation |

The [benchmark firmware](src/synth.c) runs all of these voices and effects
together. Voice counts depend on the firmware, data, and clock frequency.

## Block diagram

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

The host uploads firmware while the CPU is stopped. During playback, the
CPU reads commands, synthesizes and mixes each frame in software, and
writes it to the PCM FIFO. The timer controls when frames leave the FIFO.
See the [RTL guide](rtl/README.md) for ports and registers.

## Measured rendering cost

| Public Goma LM workload | Mean cycles/frame | Peak observed | Mean load at 50 MHz |
|---|---:|---:|---:|
| 8 PCM voices | 310.00 | 310 | 29.8% |
| PCM + PSG + FM | 478.63 | 489 | 45.9% |
| All sources + effects | 566.24 | 578 | 54.4% |

`make audio-test` measures 1,023 frame intervals per workload in Verilator
with no timer wait. The table uses public `goma-lm` at `588aa15`.
The [original small4 measurements](docs/screenv-audio.md) used the development
core at `e6b08e2` and averaged 585.33 cycles for the full mix. Load is calculated for 48,000 frames/s at 50 MHz.
At 27 MHz the budget is **562.5 cycles/frame**, below the full mix average.
The [game demo](src/game_audio.c) uses different firmware. Its 27 MHz RTL
test matched the C reference for 35,552 frames.

## Hardware demo

[![A swordsman collecting crystals in Starfall Pass on the TangConsole 138K C](docs/images/starfall-pass.png)](docs/quest.md)

HDMI capture from [Starfall Pass](docs/quest.md). ScreenV runs the game and
renders the scene. SoundV plays the music and sound effects.

**Known issue** — Audible noise has been reported repeatedly during HDMI
capture. The source is still unknown. Captured audio is also nearly mono.
See [capture measurements and isolation steps](docs/hdmi-capture.md).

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

**Goma LM is the only external RTL dependency for the SoundV core.**
A plain LM checkout is sufficient. See the [dependency table](THIRD_PARTY.md)
for optional benchmarks, board demos, and HDMI output.

Follow the [RTL setup guide](rtl/README.md) to prepare Goma LM, Verilator,
and Yosys. Then test the host interface and export a single Verilog file for
a 27 MHz input clock.

```sh
make rtl-test
make rtl-export CLOCK_KHZ=27000
```

Add **`build/rtl/soundv.v`** to your FPGA project and instantiate `soundv`.
[Host startup and recovery](rtl/README.md#host-recovery) covers the required
pre-start fault check and bounded polling. The module outputs 48 kHz stereo PCM. Your design provides the audio transport,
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

With a valid game image already in RAM, writing 0 then 1 to CONTROL
restarts the engine silently at volume 224. Send PLAY (`0x01000000`) to
start the first song. The engine clears its BSS on every boot and preserves
the bank. This restarts playback state from scratch. `SV_STOP` only stops
background music. Run `make boot-test` with LM and Verilator to check the
27 MHz public interface.

## Hardware results and limits

On the TangConsole 138K C we verified HDMI video and audio, firmware changes
with the same bitstream, and music and effects triggered by gameplay. We have
yet to verify left and right channel separation through the recording path.
The board build requires an external ScreenV distribution and Gowin tools.

GW1N synthesis with peripherals used **9,906 LUTs** for public Goma LM
and **4,098 LUTs** for the original small4 prototype. The public package
uses a different load/store unit and register file. The 138K hardware
results above apply to the original prototype.
The provisional target is 2,000 LUTs. Tang Nano 9K support, an area comparison
with dedicated PCM hardware, and the RISC-V P extension remain on the roadmap.

## Explore the repository

| Directory | Contents |
|---|---|
| [rtl/](rtl/README.md) | Synthesizable processor, LM adapter, and export scripts |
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

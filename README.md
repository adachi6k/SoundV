# SoundV

English · [日本語](README.ja.md)

SoundV is a programmable audio processor for small FPGAs. Fixed-point firmware
running on a Goma LM RISC-V core mixes PCM, synthesizes PSG and FM voices,
decodes ADPCM, and applies effects. The host can load new firmware into
16 KiB of RAM while keeping the same FPGA bitstream.

**48 kHz stereo · 16-bit PCM · 16 KiB RAM · SystemVerilog**

| Start here | What you need |
|---|---|
| [Listen on a PC](#listen-on-your-computer) | Run `make game-demo` with Make, a C compiler and Python 3 |
| [Integrate the SystemVerilog core](#integrate-the-rtl) | Goma LM v0.1.0 and the [RTL file list](rtl/README.md#add-soundv-to-a-project) |
| [Run game.bin and capture your first stereo frame](examples/minimal/README.md) | Verilator and a RISC-V toolchain |
| [Write your own firmware](examples/minimal/README.md#write-your-own-firmware) | Audio CPU memory map and sample loop |
| [Verify a build](docs/regression.md) | Source tests, full game loops and GW1N RAM checks |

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
| 8 PCM voices | 323.00 | 323 | 31.0% |
| PCM + PSG + FM | 495.62 | 505 | 47.6% |
| All sources + effects | 585.33 | 597 | 56.2% |

`make audio-test` measures 1,023 frame intervals per workload in Verilator
with no timer wait. The measurements use [Goma LM v0.1.0, LM Small](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small).
Load is calculated for 48,000 frames/s at 50 MHz.
At 27 MHz the budget is **562.5 cycles/frame**, below the full mix average.
The [game demo](src/game_audio.c) uses different firmware. Its 27 MHz RTL
[full-loop test](docs/regression.md#full-game-loops-at-27-mhz-7) matched
5,072,893 stereo frames against the C reference with zero underruns.

## Hardware demo

[![A swordsman collecting crystals in Starfall Pass on the TangConsole 138K C](docs/images/starfall-pass.png)](docs/quest.md)

HDMI capture from an earlier [Starfall Pass](docs/quest.md) prototype on
TangConsole 138K C. ScreenV runs the game and renders the scene. SoundV
plays the music and sound effects. The board bitstream is separate from
the standalone core.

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

**[Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0) is the only
external RTL dependency.** SoundV uses LM Small directly, including its
single-cycle LSU and 2R1W register file. No submodules or ScreenV checkout
are required. Run these commands after installing the [RTL tools](rtl/README.md).

```sh
make lm
make rtl-test
```

Use the SystemVerilog files and compiler options in **`build/rtl/soundv.f`**.
Instantiate `soundv` with `CLOCK_KHZ` set to your clock in kHz, for example
`soundv #(.CLOCK_KHZ(27000)) audio (...);` for 27 MHz. See the
[example wrapper](examples/minimal/top.sv) and the [host recovery guide](rtl/README.md#host-recovery)
for the pre-start fault check and bounded polling. The module outputs 48 kHz stereo PCM. Your design provides the audio transport,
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

Run `make release-test` from a clean source checkout to repeat the host,
firmware, loader and SystemVerilog checks. See the [regression guide](docs/regression.md)
for optional long playback and mapped RAM tests.

## Hardware results and limits

On the TangConsole 138K C we verified HDMI video and audio, firmware changes
with the same bitstream, and music and effects triggered by gameplay. We have
yet to verify left and right channel separation through the recording path.
The board build requires an external ScreenV distribution and Gowin tools.

GW1N synthesis of the SystemVerilog core with peripherals and Goma LM
v0.1.0 used **4,046 LUTs at the 27 MHz setting** and **4,242 LUTs at the
50 MHz setting**. Both used 73 RAM16SDP4 cells, 8 SP blocks and 4 MULT18X18
cells. These are [synthesis counts](docs/regression.md#gw1n-synthesis).
The clock parameter configures the sample timer. Board timing is unverified
for this revision.
The provisional target is 2,000 LUTs. Tang Nano 9K support, an area comparison
with dedicated PCM hardware, and the RISC-V P extension remain on the roadmap.

## Explore the repository

| Directory | Contents |
|---|---|
| [rtl/](rtl/README.md) | Synthesizable processor, LM adapter, and export scripts |
| [src/](src/) | Audio firmware and [host API](src/soundv_host.h) and [game commands](src/game_audio.h) |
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

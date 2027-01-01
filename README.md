# SoundV

[日本語](README.ja.md) · [Download v0.2.0 (ZIP)](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv-v0.2.0.zip) · [Watch the demo](docs/audio/demo.mp4?raw=true) · [Listen to the MP3](docs/audio/demo.mp3?raw=true) · [Connect your FPGA](#connect-your-fpga) · [Apache-2.0](LICENSE)

<img align="right" width="124" src="docs/images/soundv-mascot.png" alt="Goma wearing orange headphones">

**SoundV is a programmable game audio processor for FPGAs.** Send a scene change on the next bar, drop the accompaniment on the next beat or play a victory jingle and return to the interrupted music. A RISC-V processor generates the stereo mix while the game sends short commands.

**48 kHz · signed 16-bit stereo · 32 KiB shared RAM · 27 MHz example**

https://github.com/user-attachments/assets/72c28f70-0826-4307-b350-363586c2e837

**Unmute the player to hear the 21-second demo.**

[Video with mixer display](docs/audio/demo.mp4?raw=true) · [Audio only](docs/audio/demo.mp3?raw=true) · [Score and event guide](docs/standard-demo.md)

At **2.7 s** the game enters an underground room. Listen for the reflections on the next two effects. It returns outdoors at **8.9 s** and triggers a boss explosion at **9.6 s**.

At **7.125 s** the lead, bass and drums carry the melody alone. At **12 s** the music switches to Town on a bar boundary. A jingle interrupts at **14.4 s** and the music resumes at **15.9 s**. The C reference renders the audio. The display follows its actual mixer state.

## What the standard firmware can play

| Feature | Capacity and behavior |
| --- | --- |
| Melody and harmony | Six phase-modulated parts with stereo wavetable carriers, envelopes and two detuned copies |
| Rhythm | Four 24 kHz PCM drum samples covering kick, snare, hi-hat and crash |
| Game effects | 20 patches on four priority lanes. A warning can sound over repeated fire. |
| Arrangement | Eight shared slots for songs, scenes and jingles. Up to 58 distinct eight-row patterns and 256 order entries across all slots. |
| Live changes | Immediate, next beat or next bar. Six melody switches and two drum groups. Pause music while effects continue, fade the music or resume after a jingle. |
| Space | Switch between outdoors and underground during playback. Music and effects share 64 ms and 85.3 ms reflections. |

The demo uses 56 patterns for two loops and a jingle. A single pending slot holds the next timed change. See [command behavior](docs/d2-commands.md), [the synthesis loop](docs/d2.md) and [score limits](docs/d2-multi.md).

## Listen on your computer

On little-endian Ubuntu 24.04, use a checkout path without spaces. No FPGA or external RTL is needed for listening.

```sh
sudo apt-get update
sudo apt-get install -y git build-essential python3
git clone https://github.com/adachi6k/SoundV.git
cd SoundV
make demo
```

Play **`build/standard/mix.wav`** or open `bgm.wav` in the same folder to hear just the music. Plain `make` runs this demo too. [Rebuild the video and MP3](docs/standard-demo.md#recreate-the-monitor-and-listening-copies) with `make demo-media`.

## Connect your FPGA

![Host commands, shared RAM, Small DSP and the stereo output](docs/images/soundv.svg)

[Download SoundV v0.2.0 (ZIP)](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv-v0.2.0.zip) for the single-file RTL, standard firmware, C host headers and integration notes. Synthesize just [`soundv.sv`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.sv). With the CPU stopped, upload [`soundv.bin`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.bin) through the host port, then start the CPU. The [release page](https://github.com/adachi6k/SoundV/releases/tag/v0.2.0) also provides [`soundv.elf`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.elf) for validation and distribution and [SHA256SUMS](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/SHA256SUMS) for verification.

**Upgrading from v0.1.x** requires FPGA resynthesis and host changes. See the [migration guide](docs/migration.md) for RAM sizing and incompatible commands.

The default is dual-port **Small DSP** from [Goma LM v0.2.1](https://github.com/adachi6k/goma-lm/tree/v0.2.1/target/small), the only external RTL dependency. The 32 KiB includes code, state, a 25,624-byte bank and stack. For custom firmware, [other CPU and RAM configurations](rtl/README.md#cpu-options) are available.

To rebuild the firmware from source, run the following commands.

```sh
sudo apt-get install -y verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make standard-image
make standard-example-test
```

1. Choose the [source file list](rtl/README.md#add-soundv-to-a-project) or the single file below. Instantiate `soundv #(.CLOCK_KHZ(27000))` for 27 MHz. Set the parameter to the actual input frequency in kHz. Its default is 50000.
2. Keep [`build/standard/soundv.elf`](docs/image.md) for distribution. Upload **`build/standard/soundv.bin`** through the host port while stopped, then start the processor. Compatible firmware and scores can be replaced without FPGA resynthesis.
3. Send `SV_OP_PLAY` through [the C API](src/soundv.h). The [minimal example](examples/minimal/README.md) demonstrates upload, playback, scene selection, retries and fault recovery.
4. Capture each `sample_valid` pulse. Bits 15–0 carry left and 31–16 carry right. Supply I²S, HDMI or another sink and any clock crossing. There is no backpressure.

### Single-file release

After the firmware steps, use Morty 0.9.0 on Ubuntu 24.04 x86-64.

```sh
sudo apt-get install -y curl
mkdir -p build
curl -fL https://github.com/pulp-platform/morty/releases/download/v0.9.0/morty-ubuntu.22.04-x86_64.tar.gz -o build/morty.tar.gz
echo 'fc4665d329ec18b106825dfbb1d0ccf600d1d052508ba33cec89709448fbb32b  build/morty.tar.gz' | sha256sum -c -
tar -xzf build/morty.tar.gz -C build morty
export MORTY="$PWD/build/morty"
make package standard-package-example-test
```

Use only **`build/release/soundv.sv`** as the synthesis input for this IP. The package embeds the CPU and prefixes internal names. Firmware is loaded separately. See [the integration guide](docs/standard.md).

## Firmware options under consideration

One compatible FPGA build can already load a different verified image while stopped. Today the standard firmware handles scene, layer and [room changes](docs/d2-commands.md#room-control) during play. We are exploring separate firmware for games that need more FM voices, sampled instruments or spatial effects. These profiles are [roadmap ideas](docs/roadmap.md#profiles), not bundled products. Switching images interrupts audio.

## Performance and area

All **1,008,000 stereo frames** of the 21-second demo matched the C renderer at 27 MHz in RTL simulation. The mix averaged **392.046 clocks per frame** with FIFO waits removed, about 70% of the 562.5-clock budget. The maximum was 1,210 clocks. Normal playback had zero underruns.

The [12,000-frame stress test](docs/standard.md#what-is-measured) with the demo bank averaged **454.163** clocks with waits removed. The peak was 1,304 clocks. The longest run over budget was three frames. Normal playback retained at least **5 of 8** FIFO entries before consumption. The warning reached the PCM output after 191.222 µs in that test.

[GW5AST-138 Rev C placement and routing](bench/gowin/README.md) with a registered measurement shell used **5,374 Logic, 20 BSRAM and 4 DSP**. Setup and hold passed on the analyzed paths at 27 MHz. Generic clock routing and external I/O timing still need review in your board design. The audio results are RTL simulations.

## Verification

After installing the tools above, run the following from the repository root. Tested with GNU Make 4.3, GCC 13, Python 3.12, RISC-V GCC 13.2 and Verilator 5.020.

```sh
sudo apt-get install -y iverilog ffmpeg
make check demo
make d2-preview-test
make release-test package-test standard-package-example-test
```

Use `make standard-long-test` for full-length RTL comparisons. See [regression scope](docs/regression.md), [design goals](docs/vision.md), [dependency and asset credits](THIRD_PARTY.md) and [the roadmap](docs/roadmap.md).

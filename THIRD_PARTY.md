# SoundV dependencies and asset sources

SoundV is licensed under [Apache-2.0](LICENSE). **Goma LM Small is the only
external RTL used by the standalone IP.** The single-file release includes it.

| What you use | What you need |
|---|---|
| [Released `soundv.sv`](https://github.com/adachi6k/SoundV/releases/tag/v0.1.0) | A SystemVerilog toolchain. The file contains the CPU and SoundV peripherals. Load firmware separately. |
| [RTL source tree](rtl/README.md) | Run `make lm` to fetch and verify Goma LM. |
| Host tests and WAV demo | A C compiler, Make and Python 3. No RTL checkout is needed. |

## RTL in the release

[Goma LM v0.1.0](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small)
is pinned to `ccb74db4c8518eaacdc5a72e49b2a1da01ab1675` in [rtl/lm.env](rtl/lm.env).
The [Small file list](https://github.com/adachi6k/goma-lm/blob/v0.1.0/target/small/rtl.f)
selects the CPU and local memory adapter. The selected sources use
[Apache-2.0](https://github.com/adachi6k/goma-lm/blob/v0.1.0/LICENSE).

The [packaging script](rtl/package.sh) uses [Morty 0.9.0](https://github.com/pulp-platform/morty/releases/tag/v0.9.0)
to expand includes with `SYNTHESIS` defined and prefix internal names.
The generated file identifies the LM revision and transformations and includes
the Apache-2.0 license text. Morty is only needed to rebuild the package.

## Audio and images in this repository

- The [SoundV mascot](docs/images/soundv-mascot.png) adapts the
  [Goma LM v0.1.0 artwork](https://github.com/adachi6k/goma-lm/blob/v0.1.0/assets/goma-lm.png)
  with orange headphones and a white outline. The original wordmark is omitted.
- The [MP4](docs/audio/demo.mp4) and [MP3](docs/audio/demo.mp3) use SoundV’s
  [original score](bench/ridge/score.py), [sound bank and town theme](bench/game/bank.c)
  and [C renderer](src/game_audio.c). FFmpeg encodes the output of
  [the demo sequence](bench/game/demo.c). No hardware recording is used.
- The [keyboard monitor](bench/game/monitor.py) draws the video and
  [poster](docs/images/monitor.png) using NumPy, Pillow and locally installed
  DejaVu fonts. The repository contains the rendered media, not the font files.
- The separate [FM Recital](bench/music/score.py) example adapts Christian
  Petzold’s Minuet in G (1894 edition) and Scott Joplin’s Maple Leaf Rag
  (John Stark edition). See the [score sources and arrangement notes](docs/recital.md#楽譜の出典).

## Optional tests and board integrations

The [benchmark and board notes](bench/README.md) identify additional inputs
used for CPU comparisons, mapped RAM tests, ScreenV co-simulation and HDMI
output. These inputs are outside the standalone IP and its release file.

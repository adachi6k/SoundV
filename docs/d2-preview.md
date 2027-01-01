# Preview custom banks and diagnostic signals on a PC

Run `make demo` for the [standard music demo](standard.md). The targets
below are for testing the renderer and preparing custom inputs.

The preview uses the same [pattern packer](../bench/multi.py) as the
embedded image and the [C11 reference mixer](../src/d2.c). The default
input is a synthetic diagnostic signal from [bank.py](../bench/d2/bank.py)
with [the effect burst](../bench/d2/stress.txt). Start at low volume.

## Host setup

From a checkout on a little-endian Linux system, run

```sh
sudo apt-get install -y build-essential python3 ffmpeg
make d2-preview
make d2-preview-scene
make d2-preview-test
```

Tested with Python 3.12, GCC 13 and FFmpeg 7.0.2. The FFmpeg build
needs the `ebur128` filter with true peak support. Set `FFMPEG` to an
alternate executable path if needed. These targets need no FPGA,
RISC-V compiler or Goma LM checkout. FFmpeg is a separate local tool.

Open `build/d2/previews/preview/`. The default duration is 96,000 frames
(two seconds). Each frame is one left and one right sample at 48 kHz.

| Files | Use |
| --- | --- |
| `source.bank`, `plan.json` | Single-song input and the resolved [pattern order](d2-multi.md) |
| `packed.bank` | Shared bank for embedding, 25,624 bytes |
| `bgm.txt`, `mix.txt` | Absolute frame and hexadecimal command per line |
| `bgm.raw`, `mix.raw` | Unmodified signed 16-bit little-endian stereo PCM for regression |
| `bgm.wav`, `mix.wav` | Gain-adjusted listening copies |
| `manifest.json` | Input origin, renderer hash, tool version, levels, memory and SHA-256 hashes |

The two timelines start from reset. The BGM pass removes only effect
commands, preserving the timing of all other events. Supply strictly
increasing frame numbers and one valid command per event. Include a
PLAY or SONG command to start the music.

## Scene example

Open `build/d2/previews/scenes/` for the generation 4 example. Its
[order plan](../tests/fixtures/d2-preview/plan.json) and
[commands](../tests/fixtures/d2-preview/events.txt) use the same generated
instrument and drum data as the generation 3 example. The scene changes
on a beat, fades, gates layers and plays a jingle. The mixed pass adds
a warning and a shot. These are short diagnostic signals.

To verify this example against the firmware, run the following with
the [firmware tools](d2.md) installed.

```sh
p=build/d2/previews/scenes
make build/images/d2scene.elf D2_BANK="$p/source.bank" D2_PLAN="$p/plan.json"
python3 -B bench/d2_preview.py --profile scene --name scenes-checked \
  --bank "$p/source.bank" --plan "$p/plan.json" --events "$p/mix.txt" \
  --origin 'SoundV generated diagnostic bank and scene events' \
  --image build/images/d2scene.bin
cmp "$p/mix.raw" build/d2/previews/scenes-checked/mix.raw
```

## Custom inputs

This example rebuilds the diagnostic preview using the saved inputs.
Use a different `--name` for each comparison. Reusing a name replaces
that run on success. A failed level check leaves the prior run in place.

```sh
p=build/d2/previews/preview
python3 -B bench/d2_preview.py --name replay --frames 96000 \
  --bank "$p/source.bank" --plan "$p/plan.json" --events "$p/mix.txt" \
  --origin 'SoundV generated diagnostic bank and effect burst'
cmp "$p/mix.raw" build/d2/previews/replay/mix.raw
```

For custom inputs, identify the source and usage rights in `--origin`.
Use only assets you have permission to process. Omitted inputs use
the generated bank, the complete 64-block order or the effect burst,
respectively. The default renderer uses generation 3. For a generation
4 build, compile `make build/d2/render-scene` and add `--profile scene`
to support [transitions and jingles](d2-commands.md).

Instead of `--bank`, pass `--parts DIR` to assemble these eight binary
files in order. The source score uses the [single-song row format](d2.md).
The standard bank validator checks row indices, drum masks and packed
mix headroom before pattern compression.

| Part | Bytes | Encoding |
| --- | ---: | --- |
| `pitch.u32le` | 384 | 96 phase increments |
| `sine.s8` | 256 | Signed modulation table |
| `rows.u8` | 3,584 | 512 seven-byte rows |
| `waves.s16le` | 3,072 | Six tables of 128 interleaved left/right pairs |
| `kick.s8` | 3,896 | Signed mono, 24 kHz |
| `snare.s8` | 4,400 | Signed mono, 24 kHz |
| `hat.s8` | 1,616 | Signed mono, 24 kHz |
| `crash.s8` | 8,416 | Signed mono, 24 kHz |

The 32 KiB RAM reserves 6,144 bytes for engine and BSS, 25,624 for
the bank and 1,000 for stack. The diagnostic score uses 188 live bytes
out of 3,584 reserved. A smaller score frees space within that region.

With the [firmware tools](d2.md), verify the actual embedded bank using

```sh
p=build/d2/previews/preview
make d2-multi D2_BANK="$p/source.bank" D2_PLAN="$p/plan.json"
python3 -B bench/d2_preview.py --name verified --image build/d2/multi.bin
cmp "$p/packed.bank" build/d2/previews/verified/packed.bank
```

For custom data, repeat the same input and origin arguments during
verification. The image check compares the 32 KiB length and every
bank byte at offset 6,144. Use [the ELF checks](image.md) separately
for ISA compatibility, firmware generation, layout and CRC.

## Level matching

FFmpeg measures integrated loudness and true peak on both raw streams.
One common target starts at −23 LUFS and drops if either track needs
additional headroom to stay below −1.5 dBTP. Each track receives a
single constant gain. The tool remeasures the final WAV files and
requires each to be within 0.5 LU of the target, both to be within
0.5 LU of one another, and peaks at or below −1 dBTP. Silence, unmeasurable levels, inputs shorter than 400 ms and
outputs too large for a 32-bit RIFF size fail the preview check. Keep FFmpeg and compiler versions fixed when comparing hashes.

# Integrating SoundV RTL

English · [日本語](README.ja.md) · [SoundV overview](../README.md)

The top-level module [`soundv`](soundv.sv) includes a Goma LM
processor, 16 KiB of RAM, command and PCM FIFOs, and a 48 kHz
sample timer. The host design handles HDMI or I²S output and any clock
domain crossings.

[Run the minimal host and PCM example](../examples/minimal/README.md) without ScreenV.

## Prepare the tools and LM

Run the commands from the directory containing `rtl/`. Use paths without
spaces. For a standalone build, you can copy just `rtl/` from SoundV.
The Make targets and regression tests require the full repository.

On Ubuntu 24.04, install the host tools and fetch the tested LM revision.
Goma LM is the only external RTL repository required. Leave its submodules
uninitialized. If you already have this checkout, set `LM` to
its absolute path and skip the Git commands.

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator
export LM="$PWD/build/LM"
git clone https://github.com/adachi6k/goma-lm.git "$LM"
git -C "$LM" checkout --detach 588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b
```

With `LM` unset, the scripts look for `../LM` relative to the SoundV root.
If that directory is absent, they can reuse an existing LM checkout under
`../ScreenV/external/LM`. ScreenV itself is optional.

The public core uses its standard LSU and register file. SoundV's
[build script](lm/zmmul.py) disables division, groups decode patterns by
opcode and gives disassembly labels fixed widths for synthesis. Only generated
copies change. The [local port types](lm/public/obi_pkg.sv) cover the fields
used by the one-cycle adapter. For a host with another OBI package, use the
flattened Verilog export to avoid name collisions.

The original development tree at `e6b08e2` supplies the 9K-specific
`small4` configuration. Trees with `target/local_zmmul/direct.sv` use
that adapter instead. See [regression checks](../docs/regression.md).

## Check the SystemVerilog

The following commands use Verilator 5.020. Regenerate the file list after
moving the source tree because it contains absolute paths.

```sh
bash rtl/files.sh build/rtl
verilator --lint-only --top soundv -f build/rtl/soundv.f
```

In a full SoundV checkout, `make rtl-test` runs the [interface test](../tests/tb_soundv.sv)
using only public pins. It uploads a short program, checks playback and sample
timing at 50 MHz, exercises FIFO overflow, and stops the processor.

## Export a single Verilog module

The tested setup uses Yosys 0.54+15 with slang for elaboration and Yosys
0.70+post for Verilog output. Point `SLANG_YOSYS` to the first executable
(default `$HOME/oss-cad-suite/bin/yosys`) and put the second on `PATH`.

<details>
<summary>Linux x86-64 installation example</summary>

We verified the export with installed tools. The download and installation
steps below have yet to be tested on a fresh machine.

```sh
sudo apt-get install curl cmake ninja-build lld clang libfl-dev bison flex libreadline-dev gawk tcl-dev libffi-dev pkg-config zlib1g-dev libboost-system-dev libboost-filesystem-dev
mkdir -p build
curl -fL https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2025-06-15/oss-cad-suite-linux-x64-20250615.tgz | tar xz -C build
export SLANG_YOSYS="$PWD/build/oss-cad-suite/bin/yosys"
git clone https://github.com/YosysHQ/yosys.git build/yosys
git -C build/yosys checkout --detach 0c11ea098
git -C build/yosys submodule update --init --recursive
(cd build/yosys && cmake --preset release && cmake --build build-rel --config Release --parallel 4)
cmake --install build/yosys/build-rel --config Release --prefix "$PWD/build/tools"
export PATH="$PWD/build/tools/bin:$PATH"
```

</details>

Set the input clock frequency in integer kHz. The default is 50000.
The TangConsole 138K demo uses 27000.

```sh
CLOCK_KHZ=27000 bash rtl/export.sh build/rtl
```

Add only **`build/rtl/soundv.v`** to your host project. The export fixes the
clock setting and flattens the LM hierarchy, so the host can use its own LM.
When integrating SystemVerilog directly, set the `CLOCK_KHZ` parameter on
`soundv`. In either case, check that the firmware can sustain 48 kHz at
the selected clock. See the [third-party notices](../THIRD_PARTY.md) before
redistributing generated files.

## Connect the host

All signals are synchronous to the rising edge of `clk`. Assert `rst` high
to reset. For each write, assert `host_we` for one cycle with the byte offset
on `host_addr[4:0]` and the data on `host_wdata[31:0]`. The host decodes the
base address and routes the continuous `status` output to its read bus.
The [ScreenV example](../docs/screenv-audio.md) uses base address `0x10000200`.

| Offset | Access | Operation |
|---|---|---|
| `0x00` | Write | Stop with bit 0 clear or start with bit 0 set. Either write clears both FIFOs, the upload pointer, and the fault flag. |
| `0x04` | Read | Map `status[31:0]` here. Bits 0 through 3 indicate running, command FIFO full, playing, and fault, respectively. |
| `0x08` | Write | Queue one command while running and the four-word command FIFO has space. |
| `0x0c` | Write | While stopped, select a word-aligned RAM byte offset from `0x0000` to `0x3ffc`. |
| `0x10` | Write | While stopped, upload one word and advance the pointer by four bytes. |

## Load firmware and receive audio

1. Write zero to `0x00` to stop the CPU and rewind the upload pointer.
2. Write consecutive little-endian firmware words to `0x10`. Reset preserves RAM.
   Initialize any required zero-filled regions in the host or firmware.
3. **Read status before starting.** If bit 3 is set, save the stage, word
   count and raw status. Stay stopped. A write to CONTROL clears this evidence.
4. When the upload is complete and status is clear, write one to `0x00`.
   Send commands to `0x08` only while running with bits 1 and 3 clear.
5. Capture one stereo frame whenever `sample_valid` is high. The left channel
   is `sample[15:0]` and the right channel is `sample[31:16]`. Both carry
   signed 16-bit PCM. The receiver must accept each frame immediately.

For the current game firmware, CONTROL stop/start preserves the loaded bank
and resets all BSS state, including effects. With no commands, the engine
emits silence at volume 224. Send `0x01000000` to play the first song.
Playback starts from the beginning. Other firmware must
initialize its own state. Use `make boot-test` to exercise both restart paths.

Playback begins once the eight-frame PCM FIFO holds four frames. An underrun
outputs silence and sets the fault flag. Invalid uploads and command overflow
also set the flag. It stays set until reset or the next write to `0x00`.

## Host recovery

Use the [C host API](../src/soundv_host.h) with one writer and ordered MMIO.
The [ScreenV example](../bench/screenv/audio_host.h) supplies the status read
and byte-offset write callbacks. The following example assumes a word-aligned
game image and a configured `sv_io`. Each wait performs one read plus at most
`retries` further reads. Choose the budget for the host and audio clocks.
The bus must complete each access. A stalled bus needs its own timeout.

```c
sv_report boot_game(const sv_io *io, const uint32_t *image, unsigned words,
                    unsigned retries) {
  sv_report r = sv_load(io, image, words, retries);
  if (r.result == SV_OK)
    r = sv_wait_playing(io, retries);
  if (r.result == SV_OK)
    r = sv_send(io, SV_PLAY, retries);
  return r;
}
```

Include `soundv_host.h` and `game_audio.h`. The game emits silent PCM on boot.
Firmware that needs a mode command to produce its first frame must receive
that command **before** waiting for playback.

| Result | Host action |
|---|---|
| `SV_STOPPED` | Start a known valid image or reload it. |
| `SV_FULL` | A zero-retry send left the FIFO untouched. Retry later. |
| `SV_FAULT` | Save the report immediately. A sticky fault cannot clear by waiting. |
| `SV_TIMEOUT` | The retry budget expired. Inspect the stage and last status. |
| `SV_RUNNING` / `SV_BAD_IMAGE` | Correct the upload sequence or image size before retrying. |

Save `stage`, `words`, `status`, and `result` before recovery. For example,
a 4,097th streamed word produces `SV_UPLOAD`, 4097, `0x8`, and `SV_FAULT`.
`sv_load` rejects oversized images and pads valid images to 4,096 words.
For a custom transfer, call `sv_start_uploaded` with the attempted word count.
Status detects access faults but cannot verify image contents.

With a working clock and MMIO path, CONTROL=0 holds the audio CPU in reset
and clears both FIFOs and fault. No external interrupt or board reset is
required. After a failed upload, underrun, or unresponsive firmware, retry
once with a known-good image using `sv_load`. If recovery fails, save the
new report, stop the CPU and return the error to the caller. The existing
`sv_try_send` still returns 1 for a queued command and 0 otherwise.

`make boot-test` exercises these failures at the public pins and checks that
a fresh game image produces silence and then audible PCM after each recovery.

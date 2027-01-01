# Integrating SoundV RTL

English · [日本語](README.ja.md) · [SoundV overview](../README.md)

The top-level module [`soundv`](soundv.sv) includes a Goma LM
processor, 16 or 32 KiB of RAM, command and PCM FIFOs, and a 48 kHz
sample timer. The host design handles HDMI or I²S output and any clock
domain crossings.

The [standard firmware](../docs/standard.md) requires the default dual-port
Small DSP and 32 KiB. Use `make standard-example-test` for the
[host and PCM example](../examples/minimal/README.md) without ScreenV.
The optional 16 KiB setting is for smaller programs.

## Single-file integration

The [release build](../README.md#single-file-release) includes LM Small and
expands includes with `SYNTHESIS` defined. Compile only the released
`soundv.sv` for this IP. Its top is `soundv`. Internal module and package names
start with `soundv_`. The file list below is for source builds only.

## Prepare the tools and LM

Run the commands from the directory containing `rtl/`. Use paths without
spaces. For a standalone build, you can copy just `rtl/` from SoundV.
The Make targets and regression tests require the full repository.

Install the host tools on Ubuntu 24.04 and run the setup once.

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator
bash rtl/setup.sh
```

In a full SoundV tree, `make lm` runs this same script. It clones
[Goma LM v0.2.1](https://github.com/adachi6k/goma-lm/tree/v0.2.1)
to `build/goma-lm` and checks the commit against [lm.env](lm.env).
To work offline, set `LM` to an existing checkout of that commit.
Setup leaves existing checkouts untouched and rejects mismatches.

When upgrading, move an older `build/goma-lm` to an unused backup path
and rerun `make lm`, or set `LM` to a clean v0.2.1 checkout. Regenerate
the file list and any packaged IP. Keep the [Gowin register file attribute](../docs/regression.md#gowin-synthesis)
when importing the RTL. See the [Yosys-specific handling](../docs/regression.md#gw1n-synthesis)
if using `synth_gowin`.

SoundV reads `target/small/rtl.f` relative to its directory. The official
Small adapters provide one-cycle SRAM and a 2R1W register file. No source rewriting, board files,
debug modules or submodule downloads are involved.
See [regression checks](../docs/regression.md).

## CPU options

| SoundV parameter | Upstream top | Local RAM | ISA |
| --- | --- | --- | --- |
| `SMALL_DSP=1` (default) | `core_dual #(.DSP(1))` | Separate fetch and data ports | RV32I_Zmmul + Zba, Zicond and the draft operations below |
| `SMALL_DSP=0` | `core` | One shared port | RV32I_Zmmul |

[Small DSP](https://github.com/adachi6k/goma-lm/blob/v0.2.1/target/small/dsp.md)
includes all eight RV32 loads from Zilx draft 0.9 (LXH, LXW, LXHU, LXSB,
LXSH, LXSW, LXSBU, LXSHU) and five instructions from P draft 0.61
(PADD.H, PMULH.H, PSRLI.H, SATI, PACK). The multiplier is shared with
Zmmul. SATI sets the sticky saturation flag (xsat, also accessible through
xcsr). This is partial P support. Rebuild experimental binaries for these
encodings. The generation 1 game firmware works with either profile.

## RAM sizing

| `RAM_KIB` | CPU byte addresses | Last upload offset | Words | C host |
| --- | --- | --- | ---: | --- |
| 16 | `0x80000000`–`0x80003fff` | `0x3ffc` | 4,096 | `-DSV_RAM_KIB=16` |
| 32 (default) | `0x80000000`–`0x80007fff` | `0x7ffc` | 8,192 | default |

Use `soundv #(.CLOCK_KHZ(27000), .RAM_KIB(32))` for dual-port Small DSP
with 32 KiB. Both ports see the same bytes with one-cycle responses.
While running, only the CPU can access RAM. While stopped, the host owns
the data port and fetch is idle. Reset stops the CPU and resets the
upload cursor without clearing RAM. The cursor stops one word past the
end. A further write sets FAULT and cannot wrap to word zero.

Match the host build to the IP. Capacity is fixed at synthesis and is
not reported in STATUS. Rebuild the FPGA when changing capacity.
For the [standard ELF](../docs/image.md), transfer the verified flat
image in full, including padding (8,192 words). The [ER2 board
loader](../docs/loader.md) accepts only 16 KiB.

Upload only while
stopped. Keep code separate from writable data, including speculative
fetches. In dual-port mode an out-of-range fetch sets FAULT. A simultaneous
fetch and store to the same word sets FAULT and suppresses the entire store.
The host interface, timer and FIFO format are unchanged.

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

## Add SoundV to a project

Run `make rtl` or the `files.sh` command above. Use the files in
`build/rtl/soundv.f` in order, with the `SYNTHESIS` define and the LM
`src/` include directory shown in that file. Translate the Verilator flags
to your tool's project settings. Compile the sources as SystemVerilog.
If the host already uses LM, check for duplicate module and package names
before adding the file list.

Instantiate [soundv](soundv.sv) as in the [minimal wrapper](../examples/minimal/top.sv).
Set `CLOCK_KHZ` to the actual input clock in integer kHz, from 48 through
65,536 (default 50,000). The 16-bit timer sets this range. For a 100 MHz
host, supply a suitable slower clock and handle clock-domain crossings.
The parameter range guarantees neither timing closure nor firmware throughput.
At 27 MHz the average budget is 562.5 cycles per stereo frame. Check the
workload and monitor the underrun flag during playback.

## Optional GW1N synthesis

The tested setup uses Yosys 0.54+15 with slang for elaboration and Yosys
0.70+post for technology mapping. Point `SLANG_YOSYS` to the first executable
(default `$HOME/oss-cad-suite/bin/yosys`) and put the second on `PATH`.

<details>
<summary>Linux x86-64 installation example</summary>

We verified synthesis with installed tools. The download and installation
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

From a full checkout, run `make audio-area CLOCK_KHZ=27000` for the
27 MHz configuration or `make audio-area` for 50 MHz. See the
[measurements](../docs/regression.md#gw1n-synthesis).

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
| `0x0c` | Write | While stopped, select a word-aligned RAM byte offset from `0x0000` to `0x7ffc` (or `0x3ffc` at 16 KiB). |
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

The standard firmware boots silently. The playing bit reports PCM output,
including silence. Send PLAY (`0x01000000`) to start song zero after reset.
Use the [command reference](../docs/d2-commands.md) for musical pause
and stop. Stopping and starting the CPU through CONTROL clears both FIFOs.
The firmware initializes its state on both cold and warm starts.

Playback begins once the eight-frame PCM FIFO holds four frames. An underrun
outputs silence and sets the fault flag. Invalid uploads and command overflow
also set the flag. It stays set until reset or the next write to `0x00`.

## Host recovery

Use [soundv.h](../src/soundv.h) with one writer, ordered MMIO and
a configured `sv_io`. The following example expects a verified, aligned
32 KiB image in host word order. Each wait performs one read plus at most
`retries` further reads. The bus must complete each access. A stalled bus
needs its own timeout.

```c
#include "soundv.h"

sv_report boot_standard(const sv_io *io, const uint32_t *image,
                        unsigned retries) {
  sv_report r = sv_load(io, image, SV_RAM_WORDS, retries);
  if (r.result == SV_OK)
    r = sv_wait_playing(io, retries);
  if (r.result == SV_OK) {
    sv_request play = {SV_OP_PLAY, 0, 0};
    r = sv_try_send(io, SV_SCENE_CAPS, play);
  }
  return r;
}
```

The checked send makes one attempt. Keep an unsent request on `SV_FULL`
and retry it later without rebooting. `SV_OP_PLAY` is an opcode. To use
`sv_send` directly, first pack the command with `sv_encode`.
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
in the default 32 KiB configuration an 8,193rd streamed word produces `SV_UPLOAD`, 8193, `0x8`, and `SV_FAULT`.
`sv_load` rejects oversized images and pads valid images to `SV_RAM_WORDS` (4,096 or 8,192).
For a custom transfer, call `sv_start_uploaded` with the attempted word count.
Status detects access faults but cannot verify image contents.

With a working clock and MMIO path, CONTROL=0 holds the audio CPU in reset
and clears both FIFOs and fault. No external interrupt or board reset is
required. After a failed upload, underrun, or unresponsive firmware, retry
once with a known-good image using `sv_load`. If recovery fails, save the
new report, stop the CPU and return the error to the caller.
`sv_try_send` returns a `sv_report`. A successful send means queued.

`make boot-test` exercises these failures at the public pins and checks that
a fresh generation 1 game image produces silence and then audible PCM after each recovery.

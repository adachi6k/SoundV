# From the standard firmware to stereo PCM

English · [日本語](README.ja.md) · [SoundV](../../README.md)

This example drives the 32 KiB dual-port Small DSP at 27 MHz. One
host loads the standard demo, starts the first song and exercises underground
and outdoor sound with an explicit capability flag. It pauses and resumes,
selects scene 1, triggers the warning effect and stops the music.

From a clean checkout on Ubuntu 24.04, use a path without spaces and run

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make standard-example-test
```

The test prints the first nonzero stereo frame, which depends on the
bank. The [driver](test.cpp) compares every observed frame against the
[C mixer](../../src/d2.c), including valid silence before PLAY. It uses
[simulation probes](watch.sv) to align command consumption and PCM writes.
Only [top.sv](top.sv) and SoundV are needed for synthesis. To repeat the
test on the single-file RTL, install Morty 0.9.0 and run
`make standard-package-example-test MORTY=./build/morty`.

## Wire the host

Use the [SystemVerilog file list](../../rtl/README.md#add-soundv-to-a-project)
or the matching single-file RTL. Add `top.sv` and set `CLOCK_KHZ` to
the actual input frequency in kHz. Use the default 32 KiB for this image.
Drive synchronous active-high reset at power-up. The host uses one 32-byte
window at `0x10000200`. Change both `BASE` and the address in
[standard.c](standard.c) if relocating it. Use a single writer. Issue each
aligned 32-bit write for one rising edge and read status at base + 4.
Adapt the callbacks to your bus and enforce completion order for posted writes.

## Start audio

`make standard-image` generates the [checked image](../../docs/image.md).
Read `build/standard/soundv.bin` as exactly 8,192 little-endian 32-bit
words. Verify its version, length and integrity before calling the example.
Keep a known-good copy for recovery. The legacy 16 KiB board loader cannot
transfer this image. Link `standard.c` with `-Isrc -DSV_RAM_KIB=32`.

```c
#include "standard.h"

sv_result boot_music(const uint32_t image[SV_RAM_WORDS],
                     const uint32_t backup[SV_RAM_WORDS], audio_log *log) {
  return start_audio(&audio_io, image, backup, log);
}
```

1. `sv_load` writes CONTROL=0 at +0, verifies stop, uploads all words
   at +16 and checks for faults before CONTROL=1 clears status.
2. `sv_wait_playing` waits for bit 2. The timer first outputs silence.
3. `audio_command` queues PLAY at +8. Success means queued. Previously
   generated frames play before the command becomes audible.
4. Capture signed 16-bit left (bits 15–0) and right (31–16) together on
   every `valid` pulse. At 27 MHz expect intervals of 562 or 563 clocks.
   There is no backpressure. Mute while halted. Supply your own HDMI,
   I²S or other receiver. Across clock domains use an asynchronous FIFO
   carrying whole frames and handle rate differences and FIFO faults.

## Game commands

Use the [standard API](../../src/soundv.h). For example, schedule
scene 1 at the next bar and check the returned report.

```c
sv_report change_music(void) {
  return audio_command(&audio_io, (sv_request){SV_OP_SCENE, 1, SV_NEXT_BAR});
}
```

`SV_OP_PAUSE` preserves position for `SV_OP_RESUME`. `SV_OP_STOP` discards it.
Effects continue in both cases. The old game uses different command
values. See the [command rules](../../docs/d2-commands.md).

## Handle failures

- `SV_FULL` means the command was not written. Retain important requests
  and retry later. Never retransmit an accepted request.
- `SV_STOPPED` requires startup before sending commands. `SV_TIMEOUT`
  means the polling budget ran out. The example allows 16,001 reads per
  wait. A stalled bus needs a separate transaction timeout.
- Monitor fault during playback. Save the report before stopping. At
  startup the example saves failures in `audio_log`, reloads the backup
  once, and stops the CPU after a second failure. Check the count even
  after success. See [host recovery](../../rtl/README.md#host-recovery).

## Write your own firmware

The CPU starts at `0x80000000`. The default RAM ends at `0x80007fff`.
Use a matching linker script and [CPU profile](../../rtl/README.md#cpu-options).
The [standard layout](../../bench/d2/engine.ld) reserves space for the bank
and stack. Internal CPU reads at `0x10000000` report PCM full in bit 0
and command available in bit 1. Read one command at `0x10000004` only when
available. Write PCM at `0x10000008` only when space is available.

The legacy 16 KiB regression uses [player.c](player.c) and
`RAM_KIB=16`. Keep both its image and protocol separate from this example.

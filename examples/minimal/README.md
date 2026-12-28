# From game.bin to stereo PCM

English · [日本語](README.ja.md) · [SoundV](../../README.md)

This example connects a single host to SoundV at **27 MHz**. It needs
neither ScreenV nor HDMI. Run these commands from a fresh SoundV checkout
on Ubuntu 24.04. Use paths without spaces.

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
export LM="$PWD/build/LM"
git clone https://github.com/adachi6k/goma-lm.git "$LM"
git -C "$LM" checkout --detach 588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b
make example-test
```

The test builds `build/game/game.bin`, compiles [player.c](player.c) as C11,
and connects its callbacks to [top.sv](top.sv) through the
[Verilator driver](../../tests/minimal.cpp). The first nonzero stereo frame
of the bundled bank is `First PCM L=-814 R=-730`. The test checks valid
silence before PLAY, audible PCM after PLAY, restart without transfer,
recovery after one bad upload, and a safe stop after two failures.

## Wire the host

Set `CLOCK_KHZ` to the actual input clock frequency in kHz. For the
[flattened export](../../rtl/README.md#export-a-single-verilog-module),
set the frequency during export and replace `soundv #(.CLOCK_KHZ(CLOCK_KHZ)) audio`
with `soundv audio`. Use only one copy of the DUT.

The example decodes a 32-byte window at `0x10000200`. Change both `BASE`
and the address in `player.c` if relocating it. Drive synchronous active-high
`rst` at power-up. Use a single writer, aligned full-word writes for one
rising edge each and ordered MMIO. Reads at base + 4 return status.
Adapt the simple bus to your host's handshake and enforce write ordering
in the callbacks if the bus posts writes.

Read the 14,144-byte file into a word-aligned array of 3,536 little-endian
32-bit words. Keep an intact recovery image available. Link `player.c`
with `-Isrc` and call the following on your host.

```c
#include "player.h"

sv_result start_audio(const uint32_t game[GAME_WORDS], game_log *log) {
  return play_game(&board_io, game, game, log);
}
```

1. `sv_load` writes CONTROL=0 at +0, checks stopped, writes 3,536 words
   and 560 zeros at +16, then reads status **before** CONTROL=1 clears fault.
2. `sv_wait_playing` waits for bit 2. The game starts with silent frames.
   Playing means the timer is active. It says nothing about amplitude.
3. `sv_send` queues PLAY 0 (`0x01000000`) at +8. Already queued silence
   drains before the first note. Success means the command was submitted.
4. Sample signed `left` and `right` together on each `valid` pulse.
   The packed PCM word carries left in bits 15–0 and right in 31–16.
   There is no ready input. At 27 MHz the interval is 562 or 563 clocks.
   CONTROL stop clears valid and the sample on its active edge. A receiver
   should mute or inject silence when stopped. For another clock domain,
   transfer whole frames through an asynchronous FIFO and handle rate
   differences, overflow and underrun at the receiver.

Pass a null first image and a valid recovery image to restart the current
game without uploading. CONTROL stop/start preserves RAM. The current game
clears BSS, including effects, and waits silently for commands. `SV_STOP`
stops BGM only. Re-upload older game images with zero padding for a clean
start. Custom firmware must initialize its own state.

## Handle failures

Keep the caller's `game_log`. Each failed attempt saves an `sv_report`
(stage, attempted upload words, status, result) before CONTROL clears fault.
The example reloads the known-good image once. On a second failure it records
the second report, stops the CPU and returns the error. Check `log->count`
even after success. Monitor fault during playback as well.

- `SV_STOPPED` means start or reload before sending commands.
- `SV_FULL` means a nonblocking send wrote nothing. Retry when space opens.
- `SV_FAULT` is sticky. Save the report before stopping.
- `SV_TIMEOUT` means polling exhausted its budget. Each wait in this example
  allows 16,001 reads. A stalled bus needs a separate transaction timeout.

## Write your own firmware

The CPU starts at `0x80000000`. Code, data and stack share 16 KiB through
`0x80003fff`. Build for RV32I_Zmmul with the ILP32 ABI. See the
[startup](../../bench/start.S), [linker script](../../bench/link.ld)
and [render loop](../../bench/screenv/firmware.c). Device addresses below
are internal to the audio CPU.

| Address | Operation |
|---|---|
| `0x10000000` | Read bit 0 for PCM FIFO full and bit 1 for command available |
| `0x10000004` | Read one command only when available |
| `0x10000008` | Write a packed stereo word when space is available |

The benchmark waits for a mode bitmask before generating PCM. Send the mode
**before** waiting for playing. Bits 0–4 select PCM, PSG with noise, FM,
ADPCM and effects. Mode 31 is unrelated to game PLAY 0. At 27 MHz the
budget is 562.5 cycles/frame. The full benchmark averages 585.33 cycles
on the original small4 core and 566.24 on public Goma LM. Both exceed
that budget. Use the game image above for the 27 MHz example.

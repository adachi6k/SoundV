# Standard SoundV firmware

The standard target combines the generation 4 scene player with Goma LM
v0.2.1 Small DSP and 32 KiB of dual-port RAM. The processor, code, score
and host have separate roles. Your game sends events. The firmware reads
the score and renders the next stereo frame. The FPGA supplies RAM,
command and audio FIFOs, and a 48 kHz sample timer. The integrating system
supplies the actual audio sink.

The standard mixer uses six phase-modulated parts, two detuned copies,
four PCM drums and four effect lanes. Enable [underground reflections](d2-commands.md#room-control)
while the music plays. With GCC 13.2 the firmware occupies 4,036 bytes
of code and constants plus 1,424 bytes of BSS. The 6,144-byte engine area
has 684 bytes free. The bank occupies 25,624 bytes and the stack reserves
1,000 bytes. No FPGA logic changes are required for this firmware update
on a matching 32 KiB Small DSP system.

## From a clean checkout

Use Ubuntu 24.04 on a little-endian host and a path without spaces.
These commands start in the repository root. The first two require
neither an FPGA nor a RISC-V toolchain.

```sh
sudo apt-get install -y build-essential git python3
make demo
sudo apt-get install -y gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf verilator
make lm
make standard-image
make standard-example-test
make standard-audit
```

| Output in `build/standard/` | Purpose |
| --- | --- |
| `mix.wav`, `bgm.wav` | [Listen to the score](standard-demo.md) with and without effect commands |
| `plan.json`, `events.txt` | Arrangement and host event schedule for the PC demo |
| `soundv.elf` | [Distributable image](image.md) with symbols, bank, ISA requirements and CRC |
| `soundv.bin` | Verified 8,192-word RAM payload, including zero padding |
| `audit.json` | Host loop hashes and RTL stress results |

The image contains the songs, instruments and patches. The game supplies
the commands. A newly started CPU is silent. To play the first song and
request the town cue on the next bar, issue these requests at separate
game events using the [host API](../src/soundv.h).

```c
#include "soundv.h"

sv_report start_music(const sv_io *io) {
  return sv_try_send(io, SV_SCENE_CAPS, (sv_request){SV_OP_PLAY, 0, 0});
}

sv_report enter_town(const sv_io *io) {
  return sv_try_send(io, SV_SCENE_CAPS, (sv_request){SV_OP_SCENE, 1, SV_NEXT_BAR});
}
```

Check each return value. A successful request is queued. On `SV_FULL`
retry the pending request later. See [command scheduling](d2-commands.md)
for priority, pause, jingle return and replacement rules. Only one timed
change can be pending inside the engine. Song, scene and jingle IDs share
eight slots. The demo assigns 0 to Skyline Ridge, 1 to Town and 2 to the
jingle. A scene selects an arrangement, with no crossfade implied.

To keep the standard mixer and supply your own score, follow the
[custom bank instructions](d2-multi.md#build). Use the outputs from
`build/custom/` in place of the demo files below.

## Integration

1. Use [the RTL guide](../rtl/README.md) or the single-file synthesis
   input `soundv.sv`. Set `CLOCK_KHZ` to the physical clock in kHz.
   The 27 MHz example uses `27000`. The bare module defaults to 50000.
2. Verify the [generation 4 profile](image.md) on the PC. The ELF
   identifier is `d2scene`. The host cannot discover the deployed CPU,
   RAM size or protocol from the status register.
3. Follow [the minimal example](../examples/minimal/README.md) to stop,
   upload the complete binary, start, check status and dispatch commands.
   Handle failure with [bounded recovery](../rtl/README.md#host-recovery).
4. Capture each valid signed 16-bit pair. Supply clock-domain crossings
   where needed. There is no output backpressure.

Use [the migration guide](migration.md) for older firmware and tools.
For other music, see the [bank layout](d2.md), [shared patterns](d2-multi.md)
and [custom preview inputs](d2-preview.md#custom-inputs).

## What is measured

`make standard-audit` checks both 21-second C renders and two complete
passes plus one frame of each looping song (3,456,001 and 921,601 frames).
The host hashes cover continuous oscillator state across the loops. The two-loop renders start outdoors.

A separate 12,000-frame RTL test uses the demo bank with repeated fire,
room and scene changes, a boss explosion, a jingle, pause, resume and a warning. In a GCC 13.2 /
Verilator 5.020 run at 27 MHz, the 11,999 FAST intervals averaged 454.163
clocks and peaked at 1,304. The longest run above 562.5 clocks lasted three
frames. With normal consumption the minimum pre-pop occupancy was 5/8.
The warning changed the output 5,163 clocks (191.222 µs) after the host
write, measured against a second render omitting that warning. The
deepest observed stack write was 72 bytes below the top of the 1,000-byte
reservation. These values describe this workload. Compare
[the synthetic regression](d2-audit.md) separately.

The complete 21-second mix (1,008,000 stereo frames) matched the
C reference in both RTL modes. FAST averaged 392.046 clocks, peaked at
1,210 and exceeded the budget for at most one consecutive frame. The
normal FIFO minimum before consumption was five. The deepest observed
stack write was 72 bytes below the top in both modes.

Run `make standard-long-test` outside routine CI for the entire demo
in both FIFO and FAST modes and the two song loops through 64 frames
after each wrap in FIFO mode. It writes `build/standard/long.json`.
Allow time for billions of simulated cycles. For area and STA see
[the registered Gowin shell](../bench/gowin/README.md).

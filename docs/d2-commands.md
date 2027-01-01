# SoundV host commands

Include [soundv.h](../src/soundv.h) for the [standard firmware](standard.md)
(generation 4, ELF profile `d2scene`). Use one writer and ordered access to
the [SoundV port](../src/soundv_host.h). Select `SV_SCENE_CAPS` after
[verifying the image](image.md). RAM size alone cannot identify the protocol.

The [generation 1 header](../src/game_audio.h) defines different values
with overlapping names. Include only one command family in an application.
Opcode 2 stops music on generation 1 and pauses it here. Opcode 5 selects
a voice on generation 1 and resumes music here.

## Room control

Use this optional command only with a known room-capable standard image. The generation 4 identifier and CPU ISA note alone do not advertise it. Keep `SV_SCENE_CAPS` for older images and diagnostic builds. Add `SV_CAP_ROOM` for this build when encoding room requests.

```c
sv_report set_room(const sv_io *io, unsigned underground) {
  return sv_try_send(io, SV_SCENE_CAPS | SV_CAP_ROOM,
      (sv_request){SV_OP_ROOM, underground ? SV_UNDERGROUND : SV_OUTDOORS, 0});
}
```

The wire values are `14000001` for underground and `14000000` for outdoors (hex). Other values or nonzero detail are invalid. The control acts immediately without replacing a queued musical transition. Start outdoors on reset. The return ramps in about 21 ms. Echo history decays across room changes, pause and stop. Effects remain audible during pause. A change of song preserves the room. Use the existing FIFO retry rules.

## Current firmware

A command occupies one 32-bit FIFO slot. Bits 31–24 are the opcode,
23–8 are detail, and 7–0 are value. Set unused fields to zero. In `sv_request`
the fields are `{op, value, detail}`. The `SV_OP_*` constants in the table
are opcodes. Use `sv_try_send` to send a request or `sv_encode` to form
the complete wire word before calling the lower-level `sv_send`.

| Request | Word (hex) | Result |
| --- | --- | --- |
| SV_OP_PLAY | 01000000 | Start or retry at row zero and reset the drum cursors |
| SV_OP_PAUSE | 02000000 | Freeze music at its current frame |
| SV_OP_EFFECT | 03000001–03000014 | Trigger patch 1–20, including warning 20 |
| SV_OP_RESUME | 05000000 | Continue paused music at its saved position |
| SV_OP_STOP | 07000000 | Stop music and discard the resume position |

Effects continue during pause and stop. Repeated pause, resume or stop
is harmless. Resume before play or after stop has no effect. Play retains
oscillator phases and delay history. Use a CPU restart to clear all state.
Unknown opcodes are consumed and ignored. The checked API rejects
nonzero unused fields before issuing a write.

```c
#include "soundv.h"

sv_report request_warning(const sv_io *io) {
  sv_request warning = {SV_OP_EFFECT, SV_WARNING, 0};
  return sv_try_send(io, SV_SCENE_CAPS, warning);
}
```

## Full FIFO and retries

`sv_try_send` performs at most one status read and one data write.
It has no software queue. The four hardware slots are strictly FIFO.
A successful write means queued, with no completion acknowledgement.
The audio loop consumes at most one request per stereo frame.

| Result | Host action |
| --- | --- |
| SV_OK | Remove the pending request. Never retransmit it. |
| SV_FULL | No write. Keep pending controls and warnings, drop stale ordinary effects, try again on a later game update. |
| SV_STOPPED | No write. Wait for a verified running image. |
| SV_FAULT | No write. Suspend dispatch and follow [recovery](../rtl/README.md#host-recovery). |
| SV_BAD_COMMAND | Fix invalid arguments. No port access. |
| SV_UNSUPPORTED | Unknown operation or disabled capability. No port access or retry. |

Before sending, choose the lowest `sv_priority` rank among pending
requests. Transport controls (play, pause, resume, stop) precede warning,
then music changes, then other effects. Preserve order within each rank.
Do not reorder across a retry or stop boundary. Discard obsolete scene
requests when restarting. Coalesce repeated warnings and replace pending
volume or layer updates with the latest setting. Limit pending lifetimes
to the game event and clear them on image replacement. A warning cannot
evict an already queued word. Its lane priority applies after dequeue.
For a synchronous send, pass the encoded word and a finite retry count to `sv_send`.

## Selecting the engine

Run `make standard-image` for the standard music demo. For a custom
[pattern order](d2-multi.md), use the `d2scene` ELF profile with your bank
and plan. Song and scene IDs refer to the same eight slots. This example
assumes a valid order in slot 1.

```c
#include "soundv.h"

sv_report switch_on_bar(const sv_io *io) {
  sv_request change = {SV_OP_SCENE, 1, SV_NEXT_BAR};
  return sv_try_send(io, SV_SCENE_CAPS, change);
}
```

| Group | Opcode (hex) | Value | Detail |
| --- | --- | --- | --- |
| Gain | 04 SV_OP_VOLUME | Music gain 0–255 | 0 |
| Gain | 06 SV_OP_FADE | Target gain 0–255 | Duration 1–65535 ms |
| Playback | 10 SV_OP_SONG | Song ID | Timing |
| Scene | 11 SV_OP_SCENE | Scene ID | Timing |
| Scene | 12 SV_OP_JINGLE | Jingle ID | Timing |
| Scene | 13 SV_OP_LAYERS | Enabled layers, bit 0 first | Timing |

## Clock and replacement rules

- A beat spans four rows and a bar spans four beats. Their counters
  start at row zero on selection and continue through pattern loops.
  Timing 0 applies on the command frame, 1 at the next beat and 2 at
  the next bar. A request on a boundary can use that boundary.
  A stopped engine applies a timed request immediately.
- SONG and SCENE both select an order by ID (0–7) from its first row.
  Give each scene its own order and reuse blocks as needed. For example,
  scene 7 at the next bar is `0x11000207`. Missing IDs are ignored.
- One scheduled slot covers SONG, SCENE, LAYERS and JINGLE. The newest
  valid request replaces the previous one. PLAY and STOP clear this slot.
  Pausing freezes the clock and gain ramp. Immediate selection starts
  playback even when paused.
- JINGLE plays one order once, ignoring its loop. It saves the current
  song, beat, row, frame countdown, oscillators, envelopes and drum
  cursors. A second jingle replaces the first while keeping the original
  return point. The final jingle boundary can trigger a scheduled change
  even when returning to a paused song. A boundary at the restored
  position also qualifies. Returning restores the original playback state including
  pause or stop. PLAY retries the background song from row zero. STOP
  cancels the return. SONG and SCENE replace both the jingle and background.
- LAYERS enables pitched voices 0–5 with bits 0–5, kick and snare with bit 6,
  and hat and crash with bit 7. The default is 255. Disabling a part
  cuts its active notes, including any saved behind a jingle. Re-enabling takes effect at its next trigger.
  Delay history is shared and can ring out across changes.
- VOLUME sets the music gain immediately. FADE ramps from its current
  value over 48 frames per ms. Each replaces any previous ramp. Gain
  255 is unity and 0 is silent. Layer and volume settings persist across
  selections. Effects continue independently during fades and pause.

## Earlier generations

Use the [compatibility API](../src/d2_host.h) for earlier images.
`D2_MULTI_CAPS` on generation 3 enables STOP and immediate SONG IDs 0–7.
Generation 2 supports one song. Use `D2_CURRENT` for its STOP-capable
revision or `D2_LEGACY` for pre-STOP builds. Neither hardware status nor
generation 2 alone distinguishes these revisions. If unsure, limit requests
to the legacy commands. These masks are internal compatibility names.

## Verification

Both `make test` and `make check` run the host API and scene tests without
RISC-V tools or Verilator. Run `make d2-scene-test` for the
[scene regression](../tests/d2_scene.py). The host test uses distinguishable
drum cursors to check exact boundaries and return positions. The RTL
comparison uses synthetic data at 27 MHz and 48 kHz. It includes a burst
of fire every 240 frames and a warning at frame 700.

| Metric | 12,000-frame diagnostic trace |
| --- | ---: |
| FAST average / maximum cycles | 302.473 / 1173 |
| Longest run above 562 cycles | 1 frame |
| Minimum FIFO level before pop | 5 |
| Missing frames / rail samples | 0 / 0 |
| Warning write to first changed PCM at frame 701 | 5339 clocks (198 µs) |
| Immediate jingle write to first changed PCM at frame 1300 | 4767 clocks (177 µs) |
| Code and BSS / reserved bytes | 5416 / 6144 |

The comparison omits one event at a time to identify the first affected
frame. The probe times writes to those frames, including queued audio.
It excludes transport and receiver latency. The scheduled musical wait
is separate. At 256 frames per row the first beat after playback starts
is frame 1024 and the next bar is frame 4096. These measurements apply
to the tested burst, not sustained command flooding.

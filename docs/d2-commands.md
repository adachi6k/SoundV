# D2 host commands

Use [d2_host.h](../src/d2_host.h) on a single-writer host with the
[SoundV port](../src/soundv_host.h). Select the D2 protocol only for
a verified D2 image. The [game demo](../src/game_audio.h) uses another
command set, including STOP at 2 and VOICE at 5. RAM size alone cannot
identify the command set.

## Current firmware

A command occupies one 32-bit FIFO slot. Bits 31–24 are the opcode,
23–8 are detail, and 7–0 are value. Set unused fields to zero. Existing
clients can continue to send the following first four words directly.

| Request | Word (hex) | Result |
| --- | --- | --- |
| D2_PLAY | 01000000 | Start or retry at row zero and reset the drum cursors |
| D2_PAUSE | 02000000 | Freeze music at its current frame |
| D2_EFFECT | 03000001–03000014 | Trigger patch 1–20, including warning 20 |
| D2_RESUME | 05000000 | Continue paused music at its saved position |
| D2_STOP | 07000000 | Stop music and discard the resume position |

Effects continue during pause and stop. Repeated pause, resume or stop
is harmless. Resume before play or after stop has no effect. Play retains
oscillator phases and delay history. Use a CPU restart to clear all state.
Unknown opcodes are consumed and ignored. Legacy raw commands ignore
unused bits. The checked API rejects nonzero unused fields.

Use `D2_LEGACY` (zero) for pre-STOP D2 images. Select `D2_CURRENT`
for the single-song build. It adds only `D2_CAP_STOP`. Choose the
feature mask from the known firmware release. Neither the hardware
status nor ELF generation 2 distinguishes these two revisions.
When uncertain about the revision, use the legacy set.

```c
#include "d2_host.h"

sv_report request_warning(const sv_io *io) {
  d2_request warning = {D2_EFFECT, D2_WARNING, 0};
  return d2_try_send(io, D2_CURRENT, warning);
}
```

## Full FIFO and retries

`d2_try_send` performs at most one status read and one data write.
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

Before sending, choose the lowest `d2_priority` rank among pending
requests. Transport controls (play, pause, resume, stop) precede warning,
then music changes, then other effects. Preserve order within each rank.
Do not reorder across a retry or stop boundary. Discard obsolete scene
requests when restarting. Coalesce repeated warnings and replace pending
volume or layer updates with the latest setting. Limit pending lifetimes
to the game event and clear them on image replacement. A warning cannot
evict an already queued word. Its lane priority applies after dequeue.
Use `sv_send` with a finite retry count for a synchronous legacy caller.

## Selecting the engine

Generation 3 (`D2_MULTI_CAPS`) supports STOP and immediate SONG IDs 0–7.
Generation 4 (`D2_SCENE_CAPS`) adds the controls below. Build with
`make lm` and `make build/images/d2scene.elf D2_PLAN=build/plan.json`.
Use the [same order format and example plan](d2-multi.md) as generation 3.
Use the `d2scene` ELF profile. Omitting the plan builds only song zero.
The RAM transfer is still 32 KiB.

```c
sv_report switch_on_bar(const sv_io *io) {
  d2_request change = {D2_SCENE, 7, D2_NEXT_BAR};
  return d2_try_send(io, D2_SCENE_CAPS, change);
}
```

| Capability | Opcode (hex) | Value | Detail |
| --- | --- | --- | --- |
| D2_CAP_MIX | 04 D2_VOLUME | Music gain 0–255 | 0 |
| D2_CAP_MIX | 06 D2_FADE | Target gain 0–255 | Duration 1–65535 ms |
| D2_CAP_SONG | 10 D2_SONG | Song ID | Timing |
| D2_CAP_SCENE | 11 D2_SCENE | Scene ID | Timing |
| D2_CAP_SCENE | 12 D2_JINGLE | Jingle ID | Timing |
| D2_CAP_SCENE | 13 D2_LAYERS | Enabled layers, bit 0 first | Timing |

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
- LAYERS enables FM voices 0–5 with bits 0–5, kick and snare with bit 6,
  and hat and crash with bit 7. The default is 255. Disabling a part
  cuts its active notes, including any saved behind a jingle. Re-enabling takes effect at its next trigger.
  Delay history is shared and can ring out across changes.
- VOLUME sets the music gain immediately. FADE ramps from its current
  value over 48 frames per ms. Each replaces any previous ramp. Gain
  255 is unity and 0 is silent. Layer and volume settings persist across
  selections. Effects continue independently during fades and pause.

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

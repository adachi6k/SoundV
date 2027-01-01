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

## Song selection and reserved commands

For [generation 3](d2-multi.md) use `D2_MULTI_CAPS` (STOP and SONG).
Only immediate song IDs 0–7 are supported. Use `D2_NOW` and confirm
that the selected slot exists in the bank. PLAY restarts the selected
song. The single-song build rejects SONG through the checked API.

The remaining contracts describe future engines. Both current builds
reject scheduled changes, mix automation, scenes, layers and jingles
through the checked API. Enabling a host flag cannot add engine support.

| Capability | Opcode (hex) | Value | Detail |
| --- | --- | --- | --- |
| D2_CAP_MIX | 04 D2_VOLUME | Music gain 0–255 | 0 |
| D2_CAP_MIX | 06 D2_FADE | Target gain 0–255 | Duration 1–65535 ms |
| D2_CAP_SONG | 10 D2_SONG | Song ID | Timing |
| D2_CAP_SCENE | 11 D2_SCENE | Scene ID | Timing |
| D2_CAP_SCENE | 12 D2_JINGLE | Jingle ID | Timing |
| D2_CAP_SCENE | 13 D2_LAYERS | Enabled layers, bit 0 first | Timing |

Timing is 0 for immediate, 1 for next beat, 2 for next bar. SoundV owns
the musical clock. Apply immediately if no song is active. Musical
boundaries and fades freeze during pause. A new gain or fade replaces
the previous ramp. Gain 255 is unity, 0 is silent, effects are independent.
A millisecond spans 48 stereo frames. The wire format reserves bank-local IDs 0–255. Ignore
missing IDs and unsupported layer bits. Song starts at its first row.
Scene selects a bank-defined transition. A jingle temporarily replaces
music and returns to the saved position. Play and stop cancel pending
transitions and jingle returns. For example, scene 12 at the next bar
encodes as `0x1100020c`.

## Verification

Run `make test` for [legacy and checked client examples](../tests/test_d2_host.c).
Run `make lm` and `make d2-test` for scalar and RTL comparisons including
[stop, resume and warning playback](../bench/d2/stop.txt).

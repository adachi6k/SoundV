#pragma once
#include "d2_commands.h"
#include "soundv_host.h"

// Select these from the loaded firmware build, never from FIFO status.
enum {
  D2_LEGACY = 0,
  D2_CAP_STOP = 1,
  D2_CAP_MIX = 2,
  D2_CAP_SONG = 4,
  D2_CAP_SCENE = 8,
  D2_CAP_ROOM = 16,
  D2_CURRENT = D2_CAP_STOP,
  D2_MULTI_CAPS = D2_CURRENT | D2_CAP_SONG,
  D2_SCENE_CAPS = D2_MULTI_CAPS | D2_CAP_SCENE | D2_CAP_MIX
};

enum { D2_NOW, D2_NEXT_BEAT, D2_NEXT_BAR };
enum {
  D2_CONTROL_PRIORITY,
  D2_WARNING_PRIORITY,
  D2_MUSIC_PRIORITY,
  D2_EFFECT_PRIORITY
};

typedef struct {
  unsigned op, value, detail;
} d2_request;

// Rank pending requests before enqueue. Preserve order within a rank.
static inline unsigned d2_priority(d2_request q) {
  switch (q.op) {
  case D2_PLAY:
  case D2_STOP:
  case D2_PAUSE:
  case D2_RESUME:
    return D2_CONTROL_PRIORITY;
  case D2_EFFECT:
    return q.value == D2_WARNING ? D2_WARNING_PRIORITY : D2_EFFECT_PRIORITY;
  default:
    return D2_MUSIC_PRIORITY;
  }
}

// Bits 31:24 opcode, 23:8 duration or timing, 7:0 value.
// Leave the destination unchanged if the request cannot be sent.
static inline sv_result d2_encode(unsigned caps, d2_request q, uint32_t *word) {
  unsigned need = 0;
  if (!word || q.value > 255 || q.detail > 65535)
    return SV_BAD_COMMAND;
  switch (q.op) {
  case D2_STOP:
  case D2_PLAY:
  case D2_PAUSE:
  case D2_RESUME:
    need = q.op == D2_STOP ? D2_CAP_STOP : 0;
    if (q.value || q.detail)
      return SV_BAD_COMMAND;
    break;
  case D2_EFFECT:
    if (!q.value || q.value > D2_WARNING || q.detail)
      return SV_BAD_COMMAND;
    break;
  case D2_ROOM:
    if (q.value > 1 || q.detail)
      return SV_BAD_COMMAND;
    need = D2_CAP_ROOM;
    break;
  case D2_VOLUME:
    if (q.detail)
      return SV_BAD_COMMAND;
    need = D2_CAP_MIX;
    break;
  case D2_FADE:
    if (!q.detail)
      return SV_BAD_COMMAND;
    need = D2_CAP_MIX;
    break;
  case D2_SONG:
  case D2_SCENE:
  case D2_JINGLE:
  case D2_LAYERS:
    if (q.detail > D2_NEXT_BAR)
      return SV_BAD_COMMAND;
    if (q.op != D2_LAYERS && q.value >= 8 && (caps & D2_CAP_SCENE))
      return SV_BAD_COMMAND;
    if (q.op == D2_SONG && !(caps & D2_CAP_SCENE)) {
      if (q.detail != D2_NOW)
        return SV_UNSUPPORTED;
      if ((caps & D2_CAP_SONG) && q.value >= 8)
        return SV_BAD_COMMAND;
    }
    need = q.op == D2_SONG ? D2_CAP_SONG : D2_CAP_SCENE;
    break;
  default:
    return SV_UNSUPPORTED;
  }
  if ((caps & need) != need)
    return SV_UNSUPPORTED;
  *word = ((uint32_t)q.op << 24) | (q.detail << 8) | q.value;
  return SV_OK;
}

// One status read at most, no spin or automatic retry.
static inline sv_report d2_try_send(const sv_io *io, unsigned caps,
                                    d2_request q) {
  uint32_t word;
  sv_result result = d2_encode(caps, q, &word);
  if (result != SV_OK) {
    sv_report r = {result, SV_COMMAND, 0, 0};
    return r;
  }
  return sv_send(io, word, 0);
}

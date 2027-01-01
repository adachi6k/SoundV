// Standard SoundV scene firmware (generation 4). Include instead of
// game_audio.h.
#pragma once
#include "d2_host.h"

#if SV_RAM_KIB != 32
#error "The standard SoundV firmware requires 32 KiB"
#endif

typedef d2_request sv_request;
enum {
  SV_OP_PLAY = D2_PLAY,
  SV_OP_PAUSE = D2_PAUSE,
  SV_OP_RESUME = D2_RESUME,
  SV_OP_STOP = D2_STOP,
  SV_OP_EFFECT = D2_EFFECT,
  SV_WARNING = D2_WARNING,
  SV_OP_VOLUME = D2_VOLUME,
  SV_OP_FADE = D2_FADE,
  SV_OP_SONG = D2_SONG,
  SV_OP_SCENE = D2_SCENE,
  SV_OP_JINGLE = D2_JINGLE,
  SV_OP_LAYERS = D2_LAYERS,
  SV_OP_ROOM = D2_ROOM,
  SV_OUTDOORS = 0,
  SV_UNDERGROUND = 1,
  SV_CAP_ROOM = D2_CAP_ROOM,
  SV_NOW = D2_NOW,
  SV_NEXT_BEAT = D2_NEXT_BEAT,
  SV_NEXT_BAR = D2_NEXT_BAR,
  SV_SCENE_CAPS = D2_SCENE_CAPS
};

static inline unsigned sv_priority(sv_request q) { return d2_priority(q); }

static inline sv_result sv_encode(unsigned caps, sv_request q, uint32_t *word) {
  return d2_encode(caps, q, word);
}

static inline sv_report sv_try_send(const sv_io *io, unsigned caps,
                                    sv_request q) {
  return d2_try_send(io, caps, q);
}

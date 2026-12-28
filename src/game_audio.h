#pragma once
#include <stdint.h>

enum {
  SV_PLAY = 0x01000000,
  SV_STOP = 0x02000000,
  SV_EFFECT = 0x03000000,
  SV_VOLUME = 0x04000000,
  SV_VOICE = 0x05000000,
  SV_FADE = 0x06000000,
  SV_ENGINE_BYTES = 4096
};

// Host window at ScreenV 0x10000200. Use sv_send in soundv_host.h for detailed
// results.
static inline int sv_try_send(volatile uint32_t *port, uint32_t command) {
  if ((port[1] & 11) != 1)
    return 0;
  port[2] = command;
  return 1;
}

typedef struct {
  uint16_t first, end, ticks, voice;
} Track;
typedef struct {
  uint32_t step, glide, frames, wave;
} Effect;
typedef struct {
  Track songs[2];
  Effect effects[3];
  uint32_t pitch[96];
  int8_t wave[4][256], kick[768], snare[768];
  uint8_t chords[32][4], rows[1152][6];
} SoundBank;
#ifdef __cplusplus
static_assert(sizeof(SoundBank) == 10048, "bank ABI");
#else
_Static_assert(sizeof(SoundBank) == 10048, "bank ABI");
#endif
void game_command(uint32_t cmd);
uint32_t game_frame(const SoundBank *bank);

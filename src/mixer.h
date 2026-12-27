#ifndef SOUNDV_MIXER_H
#define SOUNDV_MIXER_H
#include <stdint.h>

typedef struct {
  const int16_t *samples;
  uint32_t phase, step; // unsigned Q16.16
  uint32_t mask;        // loop length in samples minus one
  int16_t left, right;  // signed Q1.15
} Voice;

// 0..32 voices, each loop a power of two, 1..65536 samples.
// Advance one frame and return signed PCM16, left in the low half.
uint32_t mix_frame(Voice *voices, unsigned count);
#endif

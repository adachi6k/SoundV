#include "mixer.h"

_Static_assert((-1 >> 1) == -1, "requires arithmetic right shift");

static uint16_t clip(int32_t sum) {
  int32_t sample = sum >> 7;
  if (sample > INT16_MAX)
    return INT16_MAX;
  if (sample < INT16_MIN)
    return (uint16_t)INT16_MIN;
  return (uint16_t)sample;
}

uint32_t mix_frame(Voice *voices, unsigned count) {
  int32_t left = 0, right = 0;
  for (unsigned i = 0; i < count; ++i) {
    Voice *v = &voices[i];
    int32_t sample = v->samples[(v->phase >> 16) & v->mask];
    v->phase += v->step;
    // Keep seven fractional bits. Each term has magnitude <= 2^22.
    left += (sample * v->left) >> 8;
    right += (sample * v->right) >> 8;
  }
  return clip(left) | ((uint32_t)clip(right) << 16);
}

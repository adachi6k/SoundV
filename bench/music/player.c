// Fixed-point SoundV player. One sequencer tick is one sixteenth at 120 bpm.
#include "score.h"
#include <stdint.h>

enum { TICK = 6000, ROWS = sizeof(events) / sizeof(events[0]) };
static uint32_t phase[5], step[5], noise;
static int gain[2], hit;
static unsigned row, position;

static inline int voice(int i, unsigned t, int release, unsigned ratio) {
  uint32_t p = phase[i] += step[i];
  int g = gain[i];
  if (release && t >= TICK - 512)
    g = g > 8 ? g - 8 : 0;
  else if (events[row][i] > 0 && t < 192 && g < 3840)
    g += 20;
  else if (g > 2048)
    g--;
  gain[i] = g;
  int mod = waveform[(p * ratio) >> 24] * g;
  return waveform[((p >> 24) + (mod >> 14)) & 255] * g >> 6;
}

static inline uint32_t frame(void) {
  unsigned t = position;
  const int8_t *notes = events[row];
  if (!t) {
    for (unsigned i = 0; i < 5; i++) {
      if (notes[i] >= 0) {
        step[i] = pitch[(unsigned)notes[i]];
        phase[i] = 0;
        if (i < 2)
          gain[i] = 0;
      }
    }
    hit = notes[5];
  }
  const int8_t *next = events[row == ROWS - 1 ? 0 : row + 1];
  int high = voice(0, t, next[0] >= 0, row < 200 ? 2 : 3);
  int low = voice(1, t, next[1] >= 0, 1);
  int left = high + (low >> 1);
  int right = low + (high >> 1);
  if (row >= 200 && row < 328) {
    int bass = (int)((phase[2] += step[2]) >> 24);
    int mix = ((bass < 128 ? bass : 255 - bass) - 64) * 32;
    if (!step[2])
      mix = 0;
    for (int i = 3; i < 5; ++i) {
      phase[i] += step[i];
      if (step[i])
        mix += phase[i] >> 31 ? 470 : -470;
    }
    if (hit && t < 3072) {
      if (hit == 3) {
        noise = noise * 1664525u + 1013904223u;
        mix += ((int)(noise >> 24) - 128) * (int)(3072 - t) >> 9;
      } else {
        mix += drum[((t * 5462u) >> 16) * 2 + hit - 1] * 32;
      }
    }
    left += mix;
    right += mix;
  }
  if (++position == TICK) {
    position = 0;
    if (++row == ROWS)
      row = 0;
  }
  return (uint16_t)left | ((uint32_t)right << 16);
}

#ifdef HOST
#include <stdio.h>
int main(void) {
  for (int i = 0; i < ROWS * TICK; ++i) {
    uint32_t pair = frame();
    if (fwrite(&pair, 4, 1, stdout) != 1)
      return 1;
  }
  return 0;
}
#else
void start(void) {
  volatile uint32_t *io = (volatile uint32_t *)0x10000000;
  for (;;) {
    while (io[0] & 1) {
    }
    io[2] = frame();
  }
}
#endif

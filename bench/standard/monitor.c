// Host-only visualization. Sample the real scene mixer at 30 Hz.
#include "d2.c"
#include <stdio.h>

static unsigned key(const D2Bank *b, int voice) {
  if (playback == PLAYING && (gain[voice] >> 16) > 250)
    for (int n = 1; n < 96; ++n)
      if (b->pitch[n] == step[voice])
        return n;
  return 0;
}

static uint32_t trace_frame(const D2Bank *b) {
  static unsigned frame;
  uint32_t sample = d2_frame(b);
  if (frame++ % 1600 == 0) {
    int on = playback == PLAYING;
    fprintf(stderr, "%u %u %u %u ", on ? song : 3, beat_row, pending >> 24,
            muted);
    for (int i = 0; i < 6; ++i)
      fprintf(stderr, "%u ", key(b, i));
    fprintf(stderr, "%d %d %d %d ", on && kick < 2 * sizeof b->kick,
            on && snare < 2 * sizeof b->snare, on && hat < 2 * sizeof b->hat,
            on && crash < 2 * sizeof b->crash);
    for (int i = 0; i < 4; ++i)
      fprintf(stderr, "%d ", lane[i].left ? (int)(lane[i].patch - patches) : 0);
    fprintf(stderr, "%u %d\n", attenuation, room_target);
  }
  return sample;
}

#define d2_frame trace_frame
#include "../d2/render.c"

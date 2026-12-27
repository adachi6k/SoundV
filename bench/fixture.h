#ifndef SOUNDV_FIXTURE_H
#define SOUNDV_FIXTURE_H
#include "mixer.h"

static inline void init_fixture(int16_t *pcm, Voice *voices, unsigned count) {
  for (unsigned i = 0; i < 256; ++i)
    pcm[i] = (int)(i * 25173u % 65536u) - 32768;
  for (unsigned i = 0; i < count; ++i)
    voices[i] = (Voice){pcm, i << 19,         32768 + 3571 * i,
                        255, 11000 + i * 100, 13000 - i * 100};
}
#endif

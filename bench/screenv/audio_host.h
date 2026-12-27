#include "images.h"

static volatile uint32_t *const sound = (volatile uint32_t *)0x10000200;

static void command(unsigned mode) {
  while (sound[1] & 2) {
  }
  sound[2] = mode;
}

static void load(const uint32_t *image, unsigned words, unsigned mode) {
  sound[0] = 0;
  while (sound[1] & 1) {
  }
  sound[3] = 0;
  for (unsigned i = 0; i < 4096; ++i)
    sound[4] = i < words ? image[i] : 0;
  sound[0] = 1;
  command(mode);
  while (!(sound[1] & 4)) {
  }
}

static void audio_boot(void) { load(pcm_image, sizeof pcm_image / 4, 1); }

static void audio_frame(unsigned frame) {
  if (frame == 0)
    load(combo_image, sizeof combo_image / 4, 2);
  else
    command(frame == 1 ? 4 : 31);
}

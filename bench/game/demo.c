#include "game_audio.h"
#include <stdio.h>

static SoundBank bank;
static void render(unsigned cmd, unsigned ms) {
  game_command(cmd);
  for (unsigned i = 0; i < ms * 48; ++i) {
    uint32_t sample = game_frame(&bank);
    fwrite(&sample, sizeof sample, 1, stdout);
  }
}

int main(void) {
  if (fread(&bank, sizeof bank, 1, stdin) != 1)
    return 1;
  render(SV_VOLUME | 224, 0);
  render(SV_PLAY, 3000);
  render(SV_EFFECT, 1500);
  render(SV_VOICE | 3, 1500);
  render(SV_EFFECT | 2, 1500);
  render(SV_FADE | 188, 1200);
  render(SV_PLAY | 1, 2400);
  render(SV_EFFECT | 1, 2400);
  render(SV_VOLUME | 144, 2400);
  render(SV_FADE | 375, 2400);
  render(SV_STOP, 200);
  render(SV_EFFECT, 400);
  return ferror(stdout);
}

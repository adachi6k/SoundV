#include "game_audio.h"
#include <assert.h>
#include <stdio.h>

static SoundBank bank;
static int active(unsigned frames) {
  unsigned any = 0;
  while (frames--)
    any |= game_frame(&bank);
  return any != 0;
}

int main(void) {
  FILE *f = fopen("build/game/bank.bin", "rb");
  assert(f && fread(&bank, sizeof bank, 1, f) == 1);
  fclose(f);
  uint32_t port[3] = {0};
  for (int i = 0; i < 16; ++i) {
    port[1] = i;
    assert(sv_try_send(port, SV_PLAY) == (i == 1 || i == 5));
  }
  assert(port[2] == SV_PLAY);
  game_command(SV_VOLUME | 224);
  assert(!active(100));
  game_command(SV_PLAY);
  uint32_t intro[512];
  for (int i = 0; i < 512; ++i)
    intro[i] = game_frame(&bank);
  game_command(SV_PLAY);
  for (int i = 0; i < 512; ++i)
    assert(game_frame(&bank) == intro[i]);
  game_command(SV_PLAY | 1);
  int different = 0;
  for (int i = 0; i < 512; ++i)
    different |= intro[i] != game_frame(&bank);
  assert(different);
  game_command(SV_VOLUME);
  assert(!active(128));
  game_command(SV_VOLUME | 224);
  assert(active(128));
  game_command(SV_EFFECT);
  game_command(SV_STOP);
  assert(active(bank.effects[0].frames));
  assert(!active(512));
  game_command(SV_PLAY | 2);
  game_command(SV_EFFECT | 3);
  assert(!active(512));
  game_command(SV_PLAY);
  game_command(SV_FADE | 3);
  assert(active(768));
  assert(!active(512));
  // The lead rests for the first four sixteenths.
  game_command(SV_PLAY);
  active(4 * bank.songs[0].ticks);
  for (int i = 0; i < 512; ++i)
    intro[i] = game_frame(&bank);
  game_command(SV_PLAY);
  game_command(SV_VOICE | 2);
  active(4 * bank.songs[0].ticks);
  different = 0;
  for (int i = 0; i < 512; ++i)
    different |= intro[i] != game_frame(&bank);
  assert(different);
  game_command(SV_STOP);
  assert(!active(128));
  // Exercise both loop boundaries with the complete data set.
  for (int i = 0; i < 2; i++) {
    Track t = bank.songs[i];
    game_command(SV_PLAY | i);
    assert(active((t.end - t.first) * t.ticks + 100));
  }
  puts("game controls and both loops passed");
}

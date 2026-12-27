#include "game_audio.h"
#include "song.h"
#include <stdio.h>
#include <string.h>

// Second cue, a four-bar town loop with a slower pulse.
static const uint8_t town[4][8] = {{64, 71, 69, 67, 62, 64, 67, 71},
                                   {72, 71, 67, 64, 60, 62, 64, 67},
                                   {69, 76, 74, 72, 71, 69, 67, 64},
                                   {66, 69, 74, 71, 66, 62, 63, 66}};

int main(void) {
  static SoundBank b;
  b.songs[0] = (Track){0, 1024, 4500, 1};
  b.songs[1] = (Track){1024, 1088, 7200, 0};
  b.effects[0] = (Effect){pitch[87], -14000u, 8192, 3};
  b.effects[1] = (Effect){pitch[71], 5300, 12288, 0};
  b.effects[2] = (Effect){pitch[45], -450u, 16384, 2};
  memcpy(b.pitch, pitch, sizeof pitch);
  memcpy(b.wave[0], sine, sizeof sine);
  memcpy(b.wave[1], brass, sizeof brass);
  memcpy(b.wave[2], basswave, sizeof basswave);
  memcpy(b.wave[3], guitar, sizeof guitar);
  memcpy(b.kick, kick, sizeof kick);
  memcpy(b.snare, snare, sizeof snare);
  memcpy(b.chords, chords, sizeof chords);
  memcpy(b.rows, song, sizeof song);
  const unsigned harmony[] = {0, 1, 4, 2};
  for (int i = 0; i < 64; i++) {
    unsigned c = harmony[i / 16];
    uint8_t row[] = {
        i & 1 ? 255 : town[i / 16][i / 2 % 8], chords[c][2], chords[c][0], c,
        chords[c][1 + (i % 3)] + 12,           i % 8 ? 0 : 1};
    memcpy(b.rows[1024 + i], row, sizeof row);
  }
  return fwrite(&b, sizeof b, 1, stdout) != 1;
}

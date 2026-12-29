// Host-only trace. Keep the audio engine and demo sequence unchanged.
#include "game_audio.c"
#include <stdio.h>

static unsigned note_number(const SoundBank *bank, unsigned pitch) {
  for (unsigned n = 1; n < 96; ++n)
    if (bank->pitch[n] == pitch)
      return n;
  return 0;
}

static uint32_t monitor_frame(const SoundBank *bank) {
  static unsigned frame;
  uint32_t sample = game_frame(bank);
  if (frame++ % (48000 / 30) == 0) {
    // Seven pitched voices, song, kick, snare, hi-hat and effect activity.
    for (int i = 0; i < 7; ++i) {
      unsigned active = song && (i != 3 || bell);
      fprintf(stderr, "%u ", active ? note_number(bank, step[i]) : 0);
    }
    fprintf(stderr, "%u %d %d %d %d\n", song, song && kick < 6144,
            song && snare < 6144, song && hat, fx_left > 0);
  }
  return sample;
}

#define game_frame monitor_frame
#include "demo.c"

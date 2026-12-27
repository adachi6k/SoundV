#include "synth.h"
#include <assert.h>

int main(void) {
  static uint32_t samples[256];
  synth_init();
  for (int i = 0; i < 256; ++i)
    assert(synth_frame(0) == 0);
  // The adaptive stream restarts on each block and is centered in stereo.
  for (int i = 0; i < 256; ++i) {
    samples[i] = synth_frame(ADPCM);
    assert((uint16_t)samples[i] == samples[i] >> 16);
  }
  assert(samples[16] != samples[48]);
  for (int i = 0; i < 256; ++i)
    assert(samples[i] == synth_frame(ADPCM));

  // A disabled voice holds phase. Reinitialization restores every source.
  for (unsigned mode = 1; mode <= 31; ++mode) {
    synth_init();
    for (int i = 0; i < 256; ++i) {
      samples[i] = synth_frame(mode);
      assert(synth_frame(0) == 0);
    }
    synth_init();
    for (int i = 0; i < 256; ++i)
      assert(samples[i] == synth_frame(mode));
  }
}

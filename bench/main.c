#include "fixture.h"

static int16_t pcm[256];
static Voice voices[CHANNELS];
static uint32_t output[128];

static uint32_t run(void) {
  init_fixture(pcm, voices, CHANNELS);
  for (unsigned i = 0; i < 128; ++i)
    output[i] = mix_frame(voices, CHANNELS);
  uint32_t hash = 0;
  for (unsigned i = 0; i < 128; ++i)
    hash = hash * 31 + output[i];
  return hash;
}

#ifdef __riscv
void start(void) {
  *(volatile uint32_t *)0x10000000 = run();
  for (;;)
    ;
}
#else
#include <stdio.h>
int main(void) { printf("%08x\n", run()); }
#endif

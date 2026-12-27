#include "../fixture.h"
#include <stdio.h>
#include <stdlib.h>

static uint32_t pair(int16_t low, int16_t high) {
  return (uint16_t)low | ((uint32_t)(uint16_t)high << 16);
}

// Words 0..159 are voice descriptors, 256..511 are PCM, 512..639 output.
int main(int argc, char **argv) {
  if (argc != 3)
    return 1;
  unsigned count = atoi(argv[1]);
  if (count > 32)
    return 1;
  int16_t samples[512];
  Voice voices[32];
  init_fixture(samples, voices, count);
  if (atoi(argv[2])) {
    for (unsigned i = 0; i < 256; i++)
      samples[256 + i] = i % 2 ? INT16_MAX : INT16_MIN;
    for (unsigned i = 0; i < count; i++) {
      voices[i] = (Voice){samples + 256 + i, 0xffff8000u, 0x18001u + i,
                          i % 2 ? 0 : 127,   INT16_MIN,   INT16_MAX};
    }
  }
  printf("@0\n");
  for (unsigned i = 0; i < count; i++) {
    Voice v = voices[i];
    printf("%08x %08x %08x %08x %08x\n",
           1024 + 2 * (unsigned)(v.samples - samples), v.phase, v.step, v.mask,
           pair(v.left, v.right));
  }
  printf("@100\n");
  for (unsigned i = 0; i < (atoi(argv[2]) ? 512u : 256u); i += 2)
    printf("%08x\n", pair(samples[i], samples[i + 1]));
  // Golden data follows the RAM image, outside the DUT address space.
  printf("@1000\n");
  for (unsigned i = 0; i < 128; i++) {
    printf("%08x\n", mix_frame(voices, count));
    for (unsigned j = 0; j < count; j++)
      printf("%08x\n", voices[j].phase);
  }
}

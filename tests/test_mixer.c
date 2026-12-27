#include "mixer.h"
#include <assert.h>
#include <stddef.h>

int main(void) {
  assert(mix_frame(NULL, 0) == 0);
  const int16_t loop[] = {1000, -2000, 3000, INT16_MIN};
  Voice v = {loop, 0xffff8000u, 0x8000, 3, 16384, -16384};
  assert(mix_frame(&v, 1) == 0x4000c000u);
  assert(v.phase == 0);
  assert(mix_frame(&v, 1) == 0xfe0c01f4u);
  assert(mix_frame(&v, 1) == 0xfe0c01f4u);
  assert(mix_frame(&v, 1) == 0x03e8fc18u);

  Voice bank[32];
  for (int i = 0; i < 32; ++i)
    bank[i] = (Voice){loop + 3, 0, 0, 0, INT16_MIN, INT16_MAX};
  assert(mix_frame(bank, 32) == 0x80007fffu);
  // Cancellation must happen before clipping.
  for (int i = 0; i < 16; ++i)
    bank[i].left = INT16_MAX;
  assert(mix_frame(bank, 32) == 0x80000010u);
  const int16_t one = 1;
  Voice pair[] = {{&one, 0, 0, 0, 16384, -1}, {&one, 0, 0, 0, 16384, 0}};
  assert(mix_frame(pair, 2) == 0xffff0001u);
}

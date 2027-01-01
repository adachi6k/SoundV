#include "d2.h"
#include "d2_mix.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  // Products not divisible by 65536 must round toward minus infinity.
  Mix m = accumulate((Mix){0, 0}, 0x0001ffffu, 0x40004000u);
  assert(m.l == -1 && m.r == 0);
  assert(decay(0x00010001, 13) == 0);
  assert(decay(0x20012001, 13) == 0x1fff1fff);
  assert(output(-40000, 40000) == 0x7fff8000);
  assert(output(32768, -32769) == 0x80007fff);
  assert(output(-1, 1) == 0x0001ffff);

  puts("PASS signed products, envelope rounding and stereo saturation");
}

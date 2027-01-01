#include "d2.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  static D2Bank b;
  b.patterns = b.used = 1;
  b.songs[0] = (D2Song){8192, 0, 1, 0};
  b.rows[0][6] = 1;
  for (unsigned i = 0; i < sizeof b.kick; ++i)
    b.kick[i] = 2;
  d2_command(0x01000000, &b);
  d2_command(0x03000001, &b);
  for (int i = 0; i < 3600; ++i)
    d2_frame(&b);
  assert(d2_frame(&b) == 0x005f005f);
  d2_command(0x07000000, &b);
  d2_command(0x03000001, &b);
  unsigned audible = 0;
  for (int i = 0; i < 3600; ++i)
    audible |= d2_frame(&b);
  assert(audible && d2_frame(&b) == 0);
  puts("PASS scene command ordering before a frame");
}

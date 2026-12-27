#include "synth.h"

void start(void) {
  volatile uint32_t *io = (volatile uint32_t *)0x10000000;
  synth_init();
  unsigned mode = 0;
  while (!(io[0] & 2)) {
  }
  for (;;) {
    unsigned status;
    do {
      status = io[0];
    } while (status & 1);
    if (status & 2)
      mode = io[1];
    io[2] = synth_frame(mode);
  }
}

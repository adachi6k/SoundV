#include "synth.h"
#include <stdio.h>

int main(void) {
  unsigned mode;
  synth_init();
  while (scanf("%u", &mode) == 1)
    printf("%08x\n", synth_frame(mode));
  return ferror(stdin) || ferror(stdout);
}

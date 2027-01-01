#include "d2.h"
#include <string.h>

// Test only. The bank begins after the firmware's 6 KiB code and state area.
static D2Bank bank;
int reference_init(const uint32_t *image) {
  memcpy(&bank, image + 6144 / 4, sizeof bank);
  return bank.songs[0].length && bank.songs[1].length;
}
void reference_command(uint32_t word) { d2_command(word, &bank); }
uint32_t reference_frame(void) { return d2_frame(&bank); }

#include "d2.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
  D2Bank bank;
  if (argc != 3 || fread(&bank, 1, sizeof bank, stdin) != sizeof bank)
    return 2;
  for (unsigned row = 0; row < sizeof bank.rows / sizeof bank.rows[0]; ++row)
    for (unsigned i = 0; i < 6; ++i)
      if (bank.rows[row][i] >= 96 && bank.rows[row][i] != 255)
        return 2;
  FILE *events = fopen(argv[2], "r");
  if (!events)
    return 3;
  unsigned at, cmd, count = strtoul(argv[1], NULL, 10);
  int read = fscanf(events, "%u %x", &at, &cmd);
  for (unsigned i = 0; i < count; i++) {
    if (read == 2 && at == i) {
#ifdef D2_MULTI
      d2_command(cmd, &bank);
#else
      d2_command(cmd);
#endif
      read = fscanf(events, "%u %x", &at, &cmd);
    }
    uint32_t frame = d2_frame(&bank);
    if (fwrite(&frame, 4, 1, stdout) != 1)
      return 4;
  }
  return read == EOF ? 0 : 5;
}

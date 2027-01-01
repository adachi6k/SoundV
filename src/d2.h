#pragma once
#include "d2_commands.h"
#include <stdint.h>

enum { D2_ROWS = 512, D2_PERIOD = 4022, D2_DELAY = 768 };
typedef struct {
  uint32_t pitch[96];
  int8_t sine[256];
  uint8_t rows[D2_ROWS][7];
  uint32_t wave[6 * 128]; // Low signed half left, high signed half right.
  int8_t kick[3896], snare[4400], hat[1616], crash[8416];
} D2Bank;
_Static_assert(sizeof(D2Bank) == 25624, "D2 bank layout");

void d2_command(uint32_t word);
uint32_t d2_frame(const D2Bank *bank);

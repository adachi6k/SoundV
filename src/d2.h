#pragma once
#include "d2_commands.h"
#include <stdint.h>

enum { D2_ROWS = 512, D2_PERIOD = 4022, D2_DELAY = 768 };
#ifdef D2_MULTI
typedef struct {
  uint16_t period, start, length, loop;
} D2Song;
#endif
typedef struct {
  uint32_t pitch[96];
  int8_t sine[256];
#ifdef D2_MULTI
  uint16_t patterns, used;
  D2Song songs[8];
  uint8_t order[256], rows[58 * 8][7], padding[12];
#else
  uint8_t rows[D2_ROWS][7];
#endif
  uint32_t wave[6 * 128]; // Low signed half left, high signed half right.
  int8_t kick[3896], snare[4400], hat[1616], crash[8416];
} D2Bank;
_Static_assert(sizeof(D2Bank) == 25624, "D2 bank layout");

#ifdef D2_MULTI
void d2_command(uint32_t word, const D2Bank *bank);
#else
void d2_command(uint32_t word);
#endif
uint32_t d2_frame(const D2Bank *bank);

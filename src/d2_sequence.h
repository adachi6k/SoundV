#pragma once
#include "d2.h"
#include <stddef.h>

// Song zero is mandatory. Never use timing bits as part of the song ID.
static unsigned song;

static int valid_song(const D2Bank *b, unsigned id) {
  if (id >= 8)
    return 0;
  const D2Song *s = &b->songs[id];
  return s->period >= 256 && s->loop < s->length &&
         s->start + s->length <= b->used && b->used <= 256;
}

static const uint8_t *next_row(const D2Bank *b, unsigned *row) {
  const D2Song *s = &b->songs[song];
  if (!valid_song(b, song) || *row >= 8u * s->length)
    return NULL;
  unsigned pattern = b->order[s->start + *row / 8];
  if (pattern >= b->patterns || pattern >= 58)
    return NULL;
  const uint8_t *r = b->rows[pattern * 8 + *row % 8];
  if (++*row == 8u * s->length)
    *row = 8u * s->loop;
  return r;
}

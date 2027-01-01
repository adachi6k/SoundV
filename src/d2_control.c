// Row and command path for the RV32 streaming loop. Keep d2.c as the
// independent PCM reference and compiler-only firmware baseline.
#include "d2.h"
#ifdef SOUNDV_STANDARD
#include "d2_room.h"
#endif
#ifdef D2_MULTI
#include "d2_sequence.h"
#endif
#include "d2_effects.h"
#include <stddef.h>

typedef struct {
  uint32_t phase[8], step[8], gain[6];
  int drum[4];
#ifndef SOUNDV_STANDARD
  int16_t delay[D2_DELAY];
#endif
} State;

#define OFFSET(type, field, n)                                                 \
  _Static_assert(offsetof(type, field) == n, #field)
OFFSET(State, step, 32);
OFFSET(State, gain, 64);
OFFSET(State, drum, 88);
#ifndef SOUNDV_STANDARD
OFFSET(State, delay, 104);
#else
uint64_t d2_room(int l, int r) { return room_frame(l, r); }
#endif
OFFSET(D2Bank, sine, 384);
OFFSET(D2Bank, wave, 4224);
OFFSET(D2Bank, kick, 7296);
OFFSET(D2Bank, snare, 11192);
OFFSET(D2Bank, hat, 15592);
OFFSET(D2Bank, crash, 17208);
OFFSET(Lane, phase, 0);
OFFSET(Lane, rate, 4);
OFFSET(Lane, left, 8);
OFFSET(Lane, low, 12);
OFFSET(Lane, out, 16);
OFFSET(Lane, patch, 20);
OFFSET(Patch, ticks, 0);
OFFSET(Patch, lane, 12);
OFFSET(Patch, scale, 4);
OFFSET(Patch, delta, 8);
OFFSET(Patch, tone, 14);
OFFSET(Patch, noise, 15);
OFFSET(Patch, filter, 16);
_Static_assert(D2_PERIOD == 4022 && D2_ROWS == 512, "row format");
_Static_assert(sizeof(Lane) == 24 && D2_DELAY == 768, "assembly strides");

extern const D2Bank bank;
static State state;
#ifdef D2_SCENES
#include "d2_scene.h"

static void snapshot(int restore) {
  typedef uint32_t Word __attribute__((may_alias));
  static Word saved[26];
  Word *live = (Word *)&state;
  for (unsigned i = 0; i < 26; ++i) {
    if (restore)
      live[i] = saved[i];
    else
      saved[i] = live[i];
  }
}
static void drums_off(void) {
  for (unsigned i = 0; i < 4; ++i)
    state.drum[i] = 0;
}
static void gate(unsigned mask) {
  for (unsigned i = 0; i < 6; ++i)
    if (mask & (1u << i))
      state.gain[i] = 0;
  for (unsigned i = 0; i < 4; ++i)
    if (mask & (64u << (i >> 1)))
      state.drum[i] = 0;
}

uint64_t d2_scale(int left, int right) {
  int g = scene_gain();
  return (uint32_t)((left * g) >> 8) |
         ((uint64_t)(uint32_t)((right * g) >> 8) << 32);
}
#else
static unsigned row;
#endif

// The complemented count preserves the position while paused.
// Drum counters run from -2*length to zero, relative to the end pointer.
int d2_control(int count, uint32_t word) {
#ifdef D2_SCENES
  count = scene_control(&bank, count, word);
#else
  switch (word >> 24) {
#ifdef D2_MULTI
  case D2_SONG:
    if (!valid_song(&bank, word & 0xffffff))
      break;
    song = word & 255;
    __attribute__((fallthrough));
#endif
  case D2_PLAY:
    row = 0;
    count = 0;
    for (unsigned i = 0; i < 4; ++i)
      state.drum[i] = 0;
    break;
  case D2_STOP:
#ifdef D2_MULTI
    count = -65536;
#else
    count = -4096;
#endif
    break;
  case D2_PAUSE:
    if (count >= 0)
      count = ~count;
    break;
  case D2_EFFECT:
    trigger(word & 255);
    break;
  case D2_RESUME:
#ifdef D2_MULTI
    if (count < 0 && count > -65536)
#else
    if (count < 0 && count >= -D2_PERIOD)
#endif
      count = ~count;
    break;
  }
#endif
  if (count)
    return count;
#ifdef D2_MULTI
  const uint8_t *r = next_row(&bank, &row);
  if (!r)
    return -65536;
#else
  const uint8_t *r = bank.rows[row];
  row = (row + 1) & (D2_ROWS - 1);
#endif
  for (unsigned i = 0; i < 6; i++) {
    unsigned note = r[i];
    if (note == 255)
      continue;
    if (!note) {
      state.gain[i] = (state.gain[i] >> 2) & 0x3fff3fffu;
      continue;
    }
    state.step[i] = bank.pitch[note];
    state.gain[i] = 32000 * 65537u;
  }
  state.step[6] = state.step[0] + (state.step[0] >> 8);
  state.step[7] = state.step[2] - (state.step[2] >> 7);
  if (r[6] & 1)
    state.drum[0] = -2 * (int)sizeof bank.kick;
  if (r[6] & 2)
    state.drum[1] = -2 * (int)sizeof bank.snare;
  if (r[6] & 4)
    state.drum[2] = -2 * (int)sizeof bank.hat;
  if (r[6] & 8)
    state.drum[3] = -2 * (int)sizeof bank.crash;
#ifdef D2_MULTI
#ifdef D2_SCENES
  if (muted)
    gate(muted);
#endif
  return bank.songs[song].period;
#else
  return D2_PERIOD;
#endif
}

extern void d2_stream(State *, const D2Bank *, Lane *)
    __attribute__((noreturn));

void start(void) { d2_stream(&state, &bank, lane); }

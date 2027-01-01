#include "d2.h"
#ifdef SOUNDV_STANDARD
#include "d2_room.h"
#endif
#ifdef D2_MULTI
#include "d2_sequence.h"
#endif
#include "d2_effects.h"
#include "d2_mix.h"

static uint32_t phase[6], step[6], gain[6], sharp, flat;
static unsigned remaining, kick, snare, hat, crash;
#ifdef D2_SCENES
#include "d2_scene.h"
static int countdown = HALTED;
static int commanded;
static void drums_off(void) { kick = snare = hat = crash = 65536; }
static void gate(unsigned mask) {
  for (int i = 0; i < 6; ++i)
    if (mask & (1u << i))
      gain[i] = 0;
  if (mask & 64)
    kick = snare = 65536;
  if (mask & 128)
    hat = crash = 65536;
}
static void snapshot(int restore) {
  static unsigned saved[24];
  unsigned *fields[] = {phase, step,   gain, &sharp, &flat,
                        &kick, &snare, &hat, &crash};
  unsigned n = 0;
  for (unsigned i = 0; i < 9; ++i)
    for (unsigned j = 0; j < (i < 3 ? 6u : 1u); ++j, ++n)
      if (restore)
        fields[i][j] = saved[n];
      else
        saved[n] = fields[i][j];
}
#else
static unsigned row;
#endif
static enum { STOPPED, PLAYING, PAUSED } playback;
#ifndef SOUNDV_STANDARD
static int16_t delay[D2_DELAY];
static unsigned cursor;
#endif

#ifdef D2_MULTI
void d2_command(uint32_t word, const D2Bank *b) {
#else
void d2_command(uint32_t word) {
#endif
#ifdef D2_SCENES
  countdown = scene_control(b, countdown, word);
  commanded = 1;
#else
  switch (word >> 24) {
#ifdef D2_MULTI
  case D2_SONG:
    if (!valid_song(b, word & 0xffffff))
      break;
    song = word & 255;
    __attribute__((fallthrough));
#endif
  case D2_PLAY:
    row = remaining = 0;
    kick = snare = hat = crash = 65536;
    playback = PLAYING;
    break;
  case D2_STOP:
    playback = STOPPED;
    break;
  case D2_PAUSE:
    if (playback == PLAYING)
      playback = PAUSED;
    break;
  case D2_EFFECT:
    trigger(word & 255);
    break;
  case D2_RESUME:
    if (playback == PAUSED)
      playback = PLAYING;
    break;
  }
#endif
}

static void advance(const D2Bank *b) {
#ifdef D2_MULTI
  const uint8_t *r = next_row(b, &row);
  if (!r) {
    playback = STOPPED;
    return;
  }
  remaining = b->songs[song].period;
#else
  remaining = D2_PERIOD;
  const uint8_t *r = b->rows[row];
  row = (row + 1) & (D2_ROWS - 1);
#endif
  for (int i = 0; i < 6; i++) {
    unsigned note = r[i];
    if (note == 255)
      continue;
    if (!note) {
      gain[i] = reduce(gain[i], 2);
      continue;
    }
    step[i] = b->pitch[note];
    gain[i] = 32000 * 65537u;
  }
  if (r[6] & 1)
    kick = 0;
  if (r[6] & 2)
    snare = 0;
  if (r[6] & 4)
    hat = 0;
  if (r[6] & 8)
    crash = 0;
}

#ifdef SOUNDV_STANDARD
static inline uint32_t modulated(const D2Bank *b, unsigned v, uint32_t p) {
  // Part zero already uses the nested lead operator chain.
  static const unsigned ratio[] = {0, 2, 3, 3, 1, 2};
  static const unsigned depth[] = {0, 7, 8, 7, 7, 6};
  int m = sine_at(b->sine, (p * ratio[v]) >> 24);
  return p + ((uint32_t)(m * (int)(gain[v] >> 16)) << depth[v]);
}
#else
#define modulated(b, v, p) (p)
#endif
static inline uint32_t wave(const D2Bank *b, unsigned voice, uint32_t p) {
  return wave_at(b->wave, voice * 128 + (p >> 25));
}
static inline Mix fm(const D2Bank *b) {
  uint32_t p = (phase[0] += step[0]);
  int a = sine_at(b->sine, (p * 3) >> 24);
  int m = sine_at(b->sine, ((p >> 23) + (a >> 2)) & 255);
  int n = sine_at(b->sine, ((p >> 24) + (m >> 2)) & 255);
  uint32_t lead = p + ((uint32_t)((n + m) * (int)(gain[0] >> 16)) << 7);
  sharp += step[0] + (step[0] >> 8);
  flat += step[2] - (step[2] >> 7);
  Mix sum = {0};
  sum = accumulate(sum, wave(b, 0, lead), gain[0]);
  sum = accumulate(sum, wave(b, 0, sharp), reduce(gain[0], 2));
  sum = accumulate(sum, wave(b, 2, flat), reduce(gain[2], 1));
  gain[0] = decay(gain[0], 14);
// Fixed shifts let the compiler interleave independent wave loads and gains.
#define VOICE(i, d)                                                            \
  do {                                                                         \
    phase[i] += step[i];                                                       \
    sum = accumulate(sum, wave(b, i, modulated(b, i, phase[i])), gain[i]);     \
    gain[i] = decay(gain[i], d);                                               \
  } while (0)
  VOICE(1, 13);
  VOICE(2, 12);
  VOICE(3, 12);
  VOICE(4, 13);
  VOICE(5, 13);
#undef VOICE
  return sum;
}

uint32_t d2_frame(const D2Bank *b) {
  int l = 0, r = 0;
#ifdef D2_SCENES
  if (!commanded && !countdown)
    countdown = scene_control(b, 0, 0);
  commanded = 0;
  playback = countdown < 0 ? STOPPED : PLAYING;
  remaining = countdown < 0 ? 0 : (unsigned)countdown;
#endif
  if (playback == PLAYING && !remaining) {
    advance(b);
#ifdef D2_SCENES
    if (playback != PLAYING)
      countdown = HALTED;
    gate(muted);
#endif
  }
  if (playback == PLAYING) {
    --remaining;
    Mix sum = fm(b);
#if defined(__riscv) && !defined(D2_SCALAR)
    l = left(sum);
    r = right(sum);
#else
    l = sum.l;
    r = sum.r;
#endif
#ifndef SOUNDV_STANDARD
    int old = delay[cursor];
    delay[cursor] = (l + r) >> 1;
    cursor = wrap(cursor + 1, D2_DELAY);
    l += old >> 3;
    r += old >> 2;
#endif
    int width = ((l - r) * 3) >> 4;
    l += width;
    r -= width;
    int mid = 0, metal = 0;
    if (kick < 2 * sizeof b->kick)
      mid += b->kick[kick++ >> 1] * 76;
    if (snare < 2 * sizeof b->snare)
      mid += b->snare[snare++ >> 1] * 68;
    if (hat < 2 * sizeof b->hat)
      metal += b->hat[hat++ >> 1] * 20;
    if (crash < 2 * sizeof b->crash)
      metal += b->crash[crash++ >> 1] * 21;
    l += mid + metal;
    r += mid + ((metal * 3) >> 2);
#ifdef D2_SCENES
    countdown = remaining;
    int g = scene_gain();
    l = (l * g) >> 8;
    r = (r * g) >> 8;
#endif
  }
  int se = (effect_frame(b) * 5) >> 3;
  l = ((l * 5) >> 3) + se;
  r = ((r * 5) >> 3) + se;
#ifdef SOUNDV_STANDARD
  uint64_t stereo = room_frame(l, r);
  l = (int32_t)stereo;
  r = (int32_t)(stereo >> 32);
#endif
  return output(l, r);
}

#ifdef __riscv
__attribute__((externally_visible)) void start(void) {
  volatile uint32_t *io = (volatile uint32_t *)0x10000000;
  extern const D2Bank bank;
  seed = 137;
  for (;;) {
    unsigned status = io[0];
    if (status) {
      if (status & 1)
        continue;
#ifdef D2_MULTI
      d2_command(io[1], &bank);
#else
      d2_command(io[1]);
#endif
    }
    io[2] = d2_frame(&bank);
  }
}
#endif

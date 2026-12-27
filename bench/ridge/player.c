// Skyline Ridge. One call produces one 48 kHz stereo pair.
#include "song.h"

enum { TICK = 4500, ROWS = 1024, DELAY = 1125, ROOM = 709 };
static uint32_t ph[11], step[11], lfo, random_state;
static unsigned row, t, bd, sd, delay_index, decimate;
static int pick, pluck, cymbal, tap, previous, send;
static int8_t echo[DELAY], room[ROOM];
static unsigned room_index;
static int early, wash;

static inline void note(int i, unsigned n) {
  if (n != 255) {
    step[i] = pitch[n];
    ph[i] = 0;
  }
}

static inline void trigger(const uint8_t *event) {
  note(0, event[0]);
  note(1, event[1]);
  note(2, event[2]);
  note(3, event[4]);
  if (event[4] != 255)
    pluck = event[4] ? 16384 : 0;
  const uint8_t *ch = chords[event[3] & 127];
  step[4] = pitch[ch[0] + 12];
  step[5] = pitch[ch[0] + 19];
  step[6] = pitch[ch[1]];
  step[7] = pitch[ch[2]];
  step[8] = pitch[ch[3]];
  step[9] = step[0] + (step[0] >> 8);
  step[10] = step[4] - (step[4] >> 8);
  if (event[3] & 128)
    pick = 16384;
  unsigned d = event[5];
  if (d & 1)
    bd = 0;
  if (d & 2)
    sd = 0;
  if (d & 8)
    cymbal = 16384;
  else if ((d & 4) && cymbal < 4200)
    cymbal = 4200;
}

static inline int fm(int i, int ratio, int vibrato, int env) {
  uint32_t p = ph[i] += step[i] + (uint32_t)(vibrato * (int)(step[i] >> 16));
  int mod = sine[(p * ratio) >> 24];
  return sine[((p >> 24) + (mod >> 3)) & 255] * env;
}

static inline int gate(int i, const uint8_t *event, const uint8_t *next) {
  if (!step[i])
    return 0;
  if (t < 128 && event[i] != 255)
    return t;
  if (t > TICK - 128 && next[i] != 255)
    return TICK - t;
  return 128;
}

static inline uint16_t clip(int v) {
  return (uint16_t)(v > 32767 ? 32767 : v < -32768 ? -32768 : v);
}

static inline uint32_t frame(void) {
  const uint8_t *event = song[row];
  const uint8_t *next = song[(row + 1) & 1023];
  if (!t)
    trigger(event);
  unsigned flags = event[5];
  int vib = sine[(lfo += 473341u) >> 24];
  int env = gate(0, event, next);
  int lead = fm(0, 2, vib, env) >> 2;
  int twin = brass[(ph[9] += step[9]) >> 24] * env >> 3;
  int answer = fm(1, 3, -vib, gate(1, event, next)) >> 2;

  // A moving octave above the refrain. The carrier stays phase-locked.
  int sheen =
      flags & 32 ? sine[(((ph[0] >> 23) + (vib >> 4)) & 255)] * env >> 4 : 0;
  int low = basswave[(ph[2] += step[2]) >> 24] * 33;
  int bell = sine[(ph[3] += step[3]) >> 24] * pluck >> 10;
  pluck -= (pluck + 2047) >> 11;
  int a = guitar[(ph[4] += step[4]) >> 24];
  int b = guitar[(ph[5] += step[5]) >> 24];
  int c = guitar[(ph[10] += step[10]) >> 24];
  int gl = (2 * a + b) * pick >> 11;
  int gr = (2 * c + b) * pick >> 11;
  pick -= (pick + 4095) >> 12;
  int s1 = strings[(ph[6] += step[6]) >> 24];
  int s2 = strings[(ph[7] += step[7]) >> 24];
  int s3 = strings[(ph[8] += step[8]) >> 24];
  int pad = flags & 32 ? 7 : 5;
  if (flags & 16) {
    low >>= 1;
    gl >>= 1;
    gr >>= 1;
  }

  int drums = 0;
  if (bd < 6144)
    drums += kick[bd++ >> 3] * 46;
  if (sd < 6144)
    drums += snare[sd++ >> 3] * 39;
  random_state = random_state * 1664525u + 1013904223u;
  int noise = (int)(random_state >> 24) - 128;
  int hat = (noise - previous) * cymbal >> 10;
  previous = noise;
  cymbal -=
      (cymbal + (cymbal > 4200 ? 8191 : 2047)) >> (cymbal > 4200 ? 13 : 11);

  // Band-limited dotted-eighth echo. Box-filter the send to 4 kHz.
  send += lead + twin + answer + bell;
  wash += bell + answer + ((gl + gr) >> 1) + (s1 + s2 + s3) * 4;
  if (++decimate == 12) {
    decimate = 0;
    tap = echo[delay_index] * 64;
    int feedback = (send * 171 >> 11) + (tap >> 2);
    echo[delay_index] = (int8_t)(feedback >> 7);
    if (++delay_index == DELAY)
      delay_index = 0;
    early = room[room_index] * 64;
    int reflection = (wash * 171 >> 11) + (early >> 1);
    room[room_index] = (int8_t)(reflection >> 7);
    if (++room_index == ROOM)
      room_index = 0;
    send = wash = 0;
  }
  int center = drums + low + lead + sheen;
  int left = center + twin + (answer >> 1) + gl + (2 * s1 + s2) * pad + hat +
             (bell >> 1) + (tap >> 2) + early;
  int right = center + (twin >> 1) + answer + gr + (s2 + 2 * s3) * pad +
              (hat >> 1) + bell + tap + (early >> 2);
  if (flags & 16) {
    left -= left >> 2;
    right -= right >> 2;
  }
  if ((flags & 64) && (row & 15) >= 12) {
    int fade = (15 - (int)(row & 15)) * 4500 + 4500 - (int)t;
    left = left * fade >> 14;
    right = right * fade >> 14;
  }
  if (++t == TICK) {
    t = 0;
    row = (row + 1) & 1023;
  }
  return clip(left) | ((uint32_t)clip(right) << 16);
}

#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  if (argc > 1)
    row = (unsigned)atoi(argv[1]) & 1023;
  bd = sd = 6144;
  int count = argc > 2 ? atoi(argv[2]) : ROWS * TICK;
  for (int i = 0; i < count; i++) {
    uint32_t v = frame();
    if (fwrite(&v, 4, 1, stdout) != 1)
      return 1;
  }
  return 0;
}
#else
void start(void) {
  volatile uint32_t *io = (volatile uint32_t *)0x10000000;
  bd = sd = 6144;
  for (;;) {
    while (io[0] & 1) {
    }
    io[2] = frame();
  }
}
#endif

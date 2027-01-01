#pragma once
#include "d2_sequence.h"

// Called once per command or row boundary. The mixer supplies the voice
// snapshot and layer hooks. Echo history and effects keep running.
static void snapshot(int restore);
static void drums_off(void);
static void gate(unsigned mask);

enum { HALTED = -65536 };
static unsigned saved_cuts;
static unsigned row, muted, saved_song, saved_row, saved_beat;
static int saved_count;
static uint32_t pending;
static unsigned attenuation, target, span, distance, error;

static unsigned background(void) { return jingle ? saved_song : song; }

static int due_now(unsigned when, int count) {
  return !when || count == HALTED ||
         (!count && !(beat_row & (when == 1 ? 3 : 15)));
}

static int scene_control(const D2Bank *b, int count, uint32_t word) {
  unsigned op = word >> 24, id = word & 255, when = (word >> 8) & 65535;
  switch (op) {
#ifdef SOUNDV_STANDARD
  case D2_ROOM:
    if (!when && id <= 1)
      room_target = id * 128;
    break;
#endif
  case D2_EFFECT:
    trigger(id);
    break;
  case D2_VOLUME:
  case D2_FADE:
    target = 255 - id;
    span = op == D2_VOLUME ? 0 : when * 48;
    error = 0;
    distance =
        target > attenuation ? target - attenuation : attenuation - target;
    if (!span)
      attenuation = target;
    break;
  case D2_PAUSE:
    if (count >= 0)
      count = ~count;
    break;
  case D2_RESUME:
    if (count < 0 && count != HALTED)
      count = ~count;
    break;
  case D2_STOP:
  case D2_PLAY:
    pending = 0;
    if (jingle)
      gate(255);
    song = background();
    jingle = 0;
    if (op == D2_STOP)
      return HALTED;
    row = beat_row = 0;
    drums_off();
    return 0;
  case D2_SONG:
  case D2_SCENE:
  case D2_JINGLE:
  case D2_LAYERS:
    if (when <= 2 && (op == D2_LAYERS || valid_song(b, id)))
      pending = word;
    break;
  }

  // Resolve timing against the outgoing clock before restoring a paused
  // or partially played background row.
  when = (pending >> 8) & 65535;
  int due = due_now(when, count);
  if (!count && jingle && row == 8u * b->songs[song].length) {
    snapshot(1);
    song = saved_song;
    row = saved_row;
    beat_row = saved_beat;
    count = saved_count;
    jingle = 0;
    gate(muted | saved_cuts);
  }
  // A short jingle may also return directly onto a background bar.
  if (!pending || (!due && !due_now(when, count)))
    return count;
  op = pending >> 24;
  id = pending & 255;
  pending = 0;
  if (op == D2_LAYERS) {
    muted = id ^ 255;
    // A re-enabled part waits for a new trigger in both mixers.
    if (jingle)
      saved_cuts |= muted;
    gate(muted);
    return count;
  }
  if (op == D2_JINGLE && !jingle) {
    saved_cuts = 0;
    saved_song = song;
    saved_row = row;
    saved_beat = beat_row;
    saved_count = count;
    snapshot(0);
  }
  jingle = op == D2_JINGLE;
  song = id;
  row = beat_row = 0;
  gate(255);
  return 0;
}

// Bresenham ramp in 48 kHz frames. At most six steps for a 1 ms full fade.
static unsigned scene_gain(void) {
  if (attenuation != target) {
    error += distance;
    while (error >= span) {
      error -= span;
      attenuation += target > attenuation ? 1 : -1;
    }
  }
  return attenuation == 255 ? 0 : 256 - attenuation;
}

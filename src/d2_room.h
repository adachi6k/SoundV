#pragma once
#include <stdint.h>

static int room_target;

// Integer division stalls within three units of the tap. Finish that step
// exactly so an enabled return reaches silence after the last reflection.
static inline int room_step(int delta) {
  return delta > -4 && delta < 4 ? delta : delta / 4;
}

// Downsample only the send. Both taps read before the write. Feedback
// uses the later tap. Ramp the return so a room change needs no buffer clear.
static inline uint64_t room_frame(int l, int r) {
  static int16_t line[512];
  static unsigned time;
  static int sum, wet, early, late, smooth_l, smooth_r;
  if (room_target)
    sum += l + r;
  if (!(++time & 7)) {
    unsigned i = (time >> 3) & 511;
    early = line[(i + 128) & 511]; // 64 ms
    late = line[i];                // 85.33 ms
    int input = (sum >> 5) + late / 2;
    line[i] = input > 32767 ? 32767 : input < -32768 ? -32768 : input;
    sum = 0;
    wet += (room_target > wet) - (room_target < wet);
  }
  smooth_l += room_step(early - smooth_l);
  smooth_r += room_step(late - smooth_r);
  l += (smooth_l * wet) >> 7;
  r += (smooth_r * wet) >> 7;
  return (uint32_t)l | ((uint64_t)(uint32_t)r << 32);
}

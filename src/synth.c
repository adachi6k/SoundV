#include "synth.h"
#include "mixer.h"
#include "tables.h"

#define STEP(hz) ((uint32_t)(((uint64_t)(hz) << 32) / 48000))
static Voice voices[8];

#ifndef PCM_ONLY
static uint32_t phase[3], noise, carrier[2], modulator[2];
static int32_t predictor, scale, filter_l, filter_r;
static unsigned cursor, envelope;

static int32_t square(unsigned i, uint32_t step) {
  phase[i] += step;
  return phase[i] >> 31 ? 1152 : -1152;
}

// Two independent two-operator voices. Modulate instantaneous frequency.
static int32_t fm(unsigned i, uint32_t pitch, uint32_t rate) {
  modulator[i] += rate;
  int32_t deviation = sine[modulator[i] >> 24] * 512;
  carrier[i] += pitch + (uint32_t)deviation;
  return sine[carrier[i] >> 24] >> 3;
}

// SoundV test format, low nibble first. Reset every 256 samples.
static int32_t decode(void) {
  if (!cursor) {
    predictor = 0;
    scale = 32;
  }
  unsigned code = codes[cursor >> 1] >> ((cursor & 1) * 4);
  cursor = (cursor + 1) & 255;
  int mag = code & 7;
  int delta = (2 * mag + 1) * scale;
  predictor += (code & 8 ? -delta : delta) >> 1;
  scale = scale * (12 + 2 * mag) >> 4;
  if (scale < 8)
    scale = 8;
  if (scale > 2048)
    scale = 2048;
  return predictor >> 2;
}

static uint16_t clip(int32_t v) {
  return (uint16_t)(v > 32767 ? 32767 : v < -32768 ? -32768 : v);
}
#endif

void synth_init(void) {
  for (unsigned i = 0; i < 8; ++i)
    voices[i] = (Voice){sine, i << 20,        43008 + 6631 * i,
                        255,  1600 - 100 * i, 900 + 100 * i};
#ifndef PCM_ONLY
  for (int i = 0; i < 3; ++i)
    phase[i] = 0;
  for (int i = 0; i < 2; ++i)
    carrier[i] = modulator[i] = 0;
  noise = 1;
  cursor = envelope = 0;
  filter_l = filter_r = 0;
#endif
}

uint32_t synth_frame(unsigned mode) {
  uint32_t pcm = mode & PCM8 ? mix_frame(voices, 8) : 0;
#ifdef PCM_ONLY
  return pcm;
#else
  int32_t l = (int16_t)pcm, r = (int16_t)(pcm >> 16);
  if (mode & PSG) {
    noise = (noise >> 1) ^ ((0u - (noise & 1)) & 0xb400u);
    int32_t center = square(1, STEP(367)) + (int)(noise & 511) - 256;
    l += center + square(0, STEP(233));
    r += center + square(2, STEP(617));
  }
  if (mode & FM) {
    l += fm(0, STEP(440), STEP(173));
    r += fm(1, STEP(647), STEP(281));
  }
  if (mode & ADPCM) {
    int32_t v = decode();
    l += v;
    r += v;
  }
  if (mode & EFFECT) {
    // One-pole low-pass and a repeating triangular gain envelope.
    filter_l += (l - filter_l) >> 2;
    filter_r += (r - filter_r) >> 2;
    envelope = (envelope + 5) & 8191;
    int gain = 4096 + (envelope > 4095 ? 8191 - envelope : envelope);
    l = filter_l * gain >> 13;
    r = filter_r * gain >> 13;
  }
  return clip(l) | ((uint32_t)clip(r) << 16);
#endif
}

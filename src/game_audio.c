#include "game_audio.h"

static unsigned song, row, tick, voice, level, fade, remaining, countdown,
    pending_fx;
static unsigned phase[7], step[7], kick, snare, bell, noise, hat;
static unsigned fx_phase, fx_step, fx_left;
static const Effect *fx;

// Commands are applied at the boundary before the next generated frame.
void game_command(uint32_t cmd) {
  unsigned arg = cmd & 0xffffff;
  switch (cmd & 0xff000000) {
  case SV_PLAY:
    if (arg < 2) {
      song = arg + 1;
      row = 0;
      tick = 0;
      remaining = 0;
      voice = 4;
      kick = snare = 6144;
      bell = hat = 0;
      noise = 1;
      for (int i = 0; i < 7; ++i)
        phase[i] = step[i] = 0;
    }
    break;
  case SV_STOP:
    song = remaining = 0;
    break;
  case SV_VOLUME:
    if (arg <= 255)
      level = arg;
    break;
  case SV_VOICE:
    if (arg < 4)
      voice = arg;
    break;
  case SV_FADE:
    if (song && arg && arg <= 65535) {
      remaining = 256;
      countdown = arg;
      fade = arg;
    }
    break;
  case SV_EFFECT:
    if (arg < 3) {
      pending_fx = arg + 1;
    }
    break;
  }
}

static int wave(const SoundBank *b, int n, unsigned w) {
  return b->wave[w][(phase[n] += step[n]) >> 24];
}

static uint16_t clip(int x) {
  return (uint16_t)(x < -32768 ? -32768 : x > 32767 ? 32767 : x);
}

uint32_t game_frame(const SoundBank *b) {
  int l = 0, r = 0;
  if (song) {
    const Track *tr = &b->songs[song - 1];
    if (!tick) {
      if (!row) {
        row = tr->first;
        if (voice == 4)
          voice = tr->voice;
      }
      const uint8_t *e = b->rows[row++];
      if (row == tr->end)
        row = tr->first;
      for (int i = 0; i < 3; i++)
        if (e[i] != 255)
          step[i] = b->pitch[e[i]];
      if (e[4] != 255) {
        step[3] = b->pitch[e[4]];
        bell = e[4] ? 8192 : 0;
      }
      for (int i = 0; i < 3; i++)
        step[4 + i] = b->pitch[b->chords[e[3] & 127][i + 1]];
      if (e[5] & 1)
        kick = 0;
      if (e[5] & 2)
        snare = 0;
      if (e[5] & 12)
        hat = e[5] & 8 ? 4096 : 1536;
    }
    if (++tick == tr->ticks)
      tick = 0;
    unsigned p = phase[0] += step[0];
    int mod = b->wave[0][(p * 2) >> 24] >> 3;
    int lead = step[0] ? b->wave[voice][((p >> 24) + mod) & 255] * 59 : 0;
    int answer = step[1] ? wave(b, 1, 1) * 34 : 0;
    int bass = step[2] ? wave(b, 2, 2) * 38 : 0;
    int arp = wave(b, 3, 0) * (int)bell >> 8;
    bell -= (bell + 2047) >> 11;
    int a = wave(b, 4, 3), m = wave(b, 5, 1), c = wave(b, 6, 3);
    int center = lead + bass + m * 10;
    if (kick < 6144)
      center += b->kick[kick++ >> 3] * 46;
    if (snare < 6144)
      center += b->snare[snare++ >> 3] * 40;
    noise = noise * 1664525u + 1013904223u;
    center += ((int)(noise >> 24) - 128) * (int)hat >> 7;
    hat -= (hat + 2047) >> 11;
    l = center + answer + (arp >> 1) + a * 20;
    r = center + (answer >> 1) + arp + c * 20;
    if (remaining) {
      int gain = (int)remaining - 1;
      l = l * gain >> 8;
      r = r * gain >> 8;
      if (!--countdown) {
        countdown = fade;
        if (!--remaining)
          song = 0;
      }
    }
  }
  if (pending_fx) {
    fx = &b->effects[pending_fx - 1];
    pending_fx = 0;
    fx_left = fx->frames;
    fx_step = fx->step;
    fx_phase = 0;
  }
  if (fx_left) {
    int v = b->wave[fx->wave][(fx_phase += fx_step) >> 24];
    fx_step += fx->glide;
    int sample = v * (int)--fx_left >> 7;
    l += sample;
    r += sample;
  }
  return clip(l * (int)level >> 8) | (uint32_t)clip(r * (int)level >> 8) << 16;
}

#ifndef HOST
void start(void) {
  volatile uint32_t *io = (volatile uint32_t *)0x10000000;
  game_command(SV_VOLUME | 224);
  for (;;) {
    unsigned status;
    do {
      status = io[0];
    } while (status & 1);
    if (status & 2)
      game_command(io[1]);
    io[2] = game_frame((const SoundBank *)(0x80000000u + SV_ENGINE_BYTES));
  }
}
#endif

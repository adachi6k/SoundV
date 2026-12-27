#include "assets.h"
#include "game_audio.h"
#include "graphics.h"

static volatile uint32_t *const audio = (volatile uint32_t *)0x10000200;
enum { LEFT = 1, RIGHT = 2, SLASH = 4, JUMP = 8, GATE = 16, AUTO = 32 };

static void upload(unsigned y, const unsigned char *data, unsigned len) {
  address(y << 8, 1);
  for (unsigned i = 0; i < len; i += 2)
    for (int n = data[i]; n; --n)
      io[0] = data[i + 1];
}

static void blit(int sx, int sy, int x, int y, int w, int h, unsigned cmd) {
  if (x < 0) {
    w += x;
    sx -= x;
    x = 0;
  }
  if (x + w > 256)
    w = 256 - x;
  if (w <= 0)
    return;
  reg(17, 32);
  pair(3, sx);
  pair(3, sy);
  pair(3, x);
  pair(3, y);
  pair(3, w);
  pair(3, h);
  io[3] = 0;
  io[3] = 0;
  io[3] = cmd;
  idle();
}

int main(void) {
  setup();
  upload(512, pass, sizeof pass);
  upload(768, bay, sizeof bay);
  upload(724, sprites, sizeof sprites);
  int x = 12, face = 1, jump = 0, slash = 0, town = 0, gems = 0;
  unsigned last = 0, step = 0, automatic = 1, music = 0;
  for (unsigned frame = 0;; frame++) {
    unsigned state = audio[1];
    if (!(state & 1))
      music = 0;
    if (!music && (state & 1))
      music = sv_try_send(audio, SV_PLAY | town);
    unsigned key = audio[5];
    unsigned pressed = key & ~last;
    last = key;
    if (pressed & AUTO)
      automatic = 1;
    if (key & 31)
      automatic = 0;
    if (automatic) {
      key = step < 94 ? RIGHT : 0;
      pressed = (step == 10 || step == 39 || step == 68) ? SLASH
                : step == 82                             ? JUMP
                : step == 148                            ? GATE
                                                         : 0;
      step = (step + 1) % 149;
    }
    if (pressed & GATE) {
      x = 12;
      face = 1;
      town ^= 1;
      slash = jump = gems = 0;
      step = 0;
      sv_try_send(audio, SV_PLAY | town);
    }
    if (key & (LEFT | RIGHT)) {
      face = (key & LEFT) ? -1 : 1;
      x += face * 2;
      if (x < 0)
        x = 0;
      if (x > 228)
        x = 228;
    }
    if ((pressed & JUMP) && !jump) {
      jump = 26;
      sv_try_send(audio, SV_EFFECT | 1);
    }
    if ((pressed & SLASH) && !slash) {
      slash = 8;
      sv_try_send(audio, SV_EFFECT);
    }
    unsigned page = (frame & 1) * 256;
    blit(0, town ? 768 : 512, 0, page, 256, 212, 0xd0);
    int y = 116 - jump * (26 - jump) / 4;
    blit(face > 0 ? 0 : 32, 724, x, page + y, 28, 40, 0x98);
    if (slash)
      blit(face > 0 ? 86 : 132, 724, face > 0 ? x + 20 : x - 32, page + y, 40,
           32, 0x98);
    for (int i = 0; i < 3; i++) {
      int pos = 72 + i * 58;
      int distance = (pos - x - 14) * face;
      if (!(gems & (1 << i)) && slash && distance >= 0 && distance < 44 &&
          y > 94) {
        gems |= 1 << i;
        sv_try_send(audio, SV_EFFECT | (gems == 7 ? 2 : 1));
      }
      if (!(gems & (1 << i)))
        blit(64, 724, pos - 8, page + 124 + ((frame >> 2) & 3), 16, 20, 0x98);
      box(201 + 14 * i, page + 6, 10, 8, gems & (1 << i) ? 254 : 74);
    }
    if (gems == 7)
      blit(180, 728, 110, page + 7, 30, 7, 0x98);
    if (jump)
      --jump;
    if (slash)
      --slash;
    frame_wait(64);
    reg(2, 31 | ((frame & 1) << 5));
    reg(1, 64);
    report(0x50000000 | (town << 24) | (gems << 16) | (x << 8) | (state & 15));
  }
}

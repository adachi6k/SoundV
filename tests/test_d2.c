#include "d2.h"
#include "d2_mix.h"
#include <assert.h>
#include <stdio.h>

// Fixed PCM words derived from the signal path, independent of the renderer.
static void test_sequence(void) {
  static D2Bank b;
  b.kick[0] = 2;
  b.kick[1] = -2;
  b.snare[0] = 4;
  b.hat[0] = 8;
  b.crash[0] = 16;
  // Row zero has no drum bits. Voice 1 advances 3/4 of a table entry
  // per frame. Only its first entry is nonzero, in both channels.
  b.pitch[1] = 3u << 23;
  b.rows[0][1] = 1;
  b.wave[128] = 0x08000800;
  b.rows[1][6] = 1;
  b.rows[511][6] = 2;

  d2_command(0x05000000);
  assert(d2_frame(&b) == 0);
  d2_command(0x02000000);
  d2_command(0x05000000);
  assert(d2_frame(&b) == 0);

  // Music time excludes the paused frame. Pin the format independently
  // of the engine constants so a timing change fails this test.
  static const struct {
    unsigned frame;
    uint32_t pcm;
  } expected[] = {
      // 2048 * 32000 / 65536 = 1000, then 5/8 gives 625.
      {0, 0x02710271},
      {1, 0},
      // Echo 125/250, width -24, then 5/8 gives 63/171.
      {767, 0},
      {768, 0x00ab003f},
      {769, 0},
      // Kick +/-2 * 76 * 5/8, each byte held for two frames.
      {4021, 0},
      {4022, 0x005f005f},
      {4023, 0x005f005f},
      {4024, 0xffa1ffa1},
      {4025, 0xffa1ffa1},
      {4026, 0},
      // Snare 4 * 68 * 5/8 = 170, then wrap to the original pulse.
      {511 * 4022 - 1, 0},
      {511 * 4022, 0x00aa00aa},
      {511 * 4022 + 1, 0x00aa00aa},
      {511 * 4022 + 2, 0},
      {512 * 4022 - 1, 0},
      {512 * 4022, 0x02710271},
  };
  d2_command(0x01000000);
  unsigned frame = 0;
  for (unsigned i = 0; i < sizeof expected / sizeof expected[0]; ++i) {
    while (frame < expected[i].frame) {
      d2_frame(&b);
      ++frame;
    }
    uint32_t pcm = d2_frame(&b);
    assert(pcm == expected[i].pcm);
    if (frame == 0) {
      d2_command(0x02000000);
      assert(d2_frame(&b) == 0);
      d2_command(0x05000000);
    }
    ++frame;
  }
}

static void test_stop(void) {
  static D2Bank b;
  b.rows[0][6] = 1;
  b.kick[0] = 2;
  b.kick[1] = -2;
  for (int paused = 0; paused < 2; ++paused) {
    d2_command(0x01000000);
    assert(d2_frame(&b) == 0x005f005f);
    assert(d2_frame(&b) == 0x005f005f);
    if (paused)
      d2_command(0x02000000);
    d2_command(0x07000000);
    assert(d2_frame(&b) == 0);
    d2_command(0x05000000);
    assert(d2_frame(&b) == 0);
    d2_command(0x01000000);
    assert(d2_frame(&b) == 0x005f005f);
  }

  for (int after = 0; after < 2; ++after) {
    d2_command(0x01000000);
    if (!after) {
      d2_command(0x03000001);
      (void)d2_frame(&b);
    }
    d2_command(0x07000000);
    if (after)
      d2_command(0x03000001);
    uint32_t audible = 0;
    for (int i = 0; i < 64; ++i)
      audible |= d2_frame(&b);
    assert(audible);
    for (int i = 0; i < 48000; ++i)
      (void)d2_frame(&b);
    assert(d2_frame(&b) == 0);
  }
}

int main(void) {
  test_sequence();
  test_stop();
  puts("PASS D2 STOP, restart and independent effects");
  puts("PASS D2 reset, resume, delay, drums and row 511 wrap");
  // Products not divisible by 65536 must round toward minus infinity.
  Mix m = accumulate((Mix){0, 0}, 0x0001ffffu, 0x40004000u);
  assert(m.l == -1 && m.r == 0);
  assert(decay(0x00010001, 13) == 0);
  assert(decay(0x20012001, 13) == 0x1fff1fff);
  assert(output(-40000, 40000) == 0x7fff8000);
  assert(output(32768, -32769) == 0x80007fff);
  assert(output(-1, 1) == 0x0001ffff);

  puts("PASS signed products, envelope rounding and stereo saturation");
}

#include "d2_room.h"
#include "soundv.h"
#include <assert.h>

static void room_impulse(void) {
  // Do not leak outdoor input when the room is first enabled.
  for (int i = 0; i < 8; ++i)
    assert(room_frame(12000, 12000) == (12000ull << 32 | 12000));
  room_target = 128;
  for (int i = 0; i < 8192; ++i)
    assert(room_frame(0, 0) == 0);
  for (int i = 0; i < 8; ++i)
    assert(room_frame(12000, 12000) == (12000ull << 32 | 12000));
  for (int i = 1; i <= 8192; ++i) {
    uint64_t y = room_frame(0, 0);
    if (i < 3072)
      assert(y == 0);
    if (i == 3072)
      assert((int32_t)y == 1500);
    if (i < 4096)
      assert((y >> 32) == 0);
    if (i == 4096)
      assert((y >> 32) == 1500);
    if (i == 8192)
      assert((y >> 32) >= 750 && (y >> 32) <= 753);
  }
  room_target = 0;
  for (int i = 0; i < 1024; ++i)
    room_frame(0, 0);
  for (int i = 0; i < 8192; ++i)
    assert(room_frame(0, 0) == 0);
}

static void room_commands(void) {
  unsigned caps = SV_SCENE_CAPS | SV_CAP_ROOM;
  sv_request q = {SV_OP_ROOM, SV_UNDERGROUND, 0};
  uint32_t word = 42;
  assert(sv_encode(SV_SCENE_CAPS, q, &word) == SV_UNSUPPORTED && word == 42);
  assert(sv_encode(caps, q, &word) == SV_OK && word == 0x14000001);
  q.value = SV_OUTDOORS;
  assert(sv_encode(caps, q, &word) == SV_OK && word == 0x14000000);
  q.value = 2;
  assert(sv_encode(caps, q, &word) == SV_BAD_COMMAND && word == 0x14000000);
  q.value = 0;
  q.detail = 1;
  assert(sv_encode(caps, q, &word) == SV_BAD_COMMAND && word == 0x14000000);
}

_Static_assert(SV_RAM_WORDS == 8192, "default RAM capacity");

int main(void) {
  room_commands();
  room_impulse();
  const sv_request commands[] = {{SV_OP_PLAY, 0, 0},
                                 {SV_OP_PAUSE, 0, 0},
                                 {SV_OP_RESUME, 0, 0},
                                 {SV_OP_STOP, 0, 0},
                                 {SV_OP_EFFECT, SV_WARNING, 0},
                                 {SV_OP_VOLUME, 255, 0},
                                 {SV_OP_FADE, 0, 100},
                                 {SV_OP_SONG, 0, SV_NOW},
                                 {SV_OP_SCENE, 1, SV_NEXT_BAR},
                                 {SV_OP_JINGLE, 2, 0},
                                 {SV_OP_LAYERS, 65, SV_NEXT_BEAT}};
  const uint32_t words[] = {0x01000000, 0x02000000, 0x05000000, 0x07000000,
                            0x03000014, 0x040000ff, 0x06006400, 0x10000000,
                            0x11000201, 0x12000002, 0x13000141};
  for (unsigned i = 0; i < sizeof words / sizeof words[0]; ++i) {
    uint32_t word;
    assert(sv_encode(SV_SCENE_CAPS, commands[i], &word) == SV_OK);
    assert(word == words[i]);
  }
  assert(sv_priority(commands[4]) < sv_priority(commands[5]));
}

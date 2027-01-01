#include "soundv.h"
#include <assert.h>

_Static_assert(SV_RAM_WORDS == 8192, "default RAM capacity");

int main(void) {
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

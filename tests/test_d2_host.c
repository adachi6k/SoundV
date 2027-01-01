#include "d2_host.h"
#include <assert.h>
#include <stdio.h>

static unsigned reads, count, writes;
static uint32_t fifo[4], state = 1;
static uint32_t status(void) {
  ++reads;
  return state | (count == 4 ? 2 : 0);
}
static void write_port(unsigned offset, uint32_t value) {
  assert(offset == 8 && state == 1 && count < 4);
  fifo[count++] = value;
  ++writes;
}
static const sv_io io = {status, write_port};

static void legacy_client(void) {
  assert(sv_send(&io, 0x01000000, 0).result == SV_OK);
  assert(sv_send(&io, 0x02000000, 0).result == SV_OK);
  assert(sv_send(&io, 0x03000014, 0).result == SV_OK);
  assert(sv_send(&io, 0x05000000, 0).result == SV_OK);
}

static void modern_client(void) {
  const d2_request sequence[] = {{D2_PLAY, 0, 0},
                                 {D2_PAUSE, 0, 0},
                                 {D2_EFFECT, D2_WARNING, 0},
                                 {D2_RESUME, 0, 0}};
  uint32_t old[4];
  for (unsigned i = 0; i < 4; ++i)
    old[i] = fifo[i];
  count = 0;
  for (unsigned i = 0; i < 4; ++i) {
    assert(d2_try_send(&io, D2_LEGACY, sequence[i]).result == SV_OK);
    assert(fifo[i] == old[i]);
  }
  d2_request stop = {D2_STOP, 0, 0};
  unsigned before = reads;
  assert(d2_try_send(&io, D2_LEGACY, stop).result == SV_UNSUPPORTED);
  assert(d2_try_send(&io, D2_CURRENT, (d2_request){D2_SCENE, 1, 0}).result ==
         SV_UNSUPPORTED);
  assert(d2_try_send(&io, D2_CURRENT, (d2_request){D2_EFFECT, 0, 0}).result ==
         SV_BAD_COMMAND);
  assert(reads == before && writes == 8);
  assert(d2_try_send(&io, D2_CURRENT, stop).result == SV_FULL);
  assert(reads == before + 1 && writes == 8);
  // Retry after consumer progress. Never replay a successful write.
  count = 0;
  assert(d2_try_send(&io, D2_CURRENT, stop).result == SV_OK);
  assert(fifo[0] == 0x07000000 && writes == 9);
  state = 0;
  assert(d2_try_send(&io, D2_CURRENT, stop).result == SV_STOPPED);
  state = 11;
  assert(d2_try_send(&io, D2_CURRENT, stop).result == SV_FAULT);
  assert(writes == 9);
  d2_request scene = {D2_SCENE, 12, D2_NEXT_BAR}, shot = {D2_EFFECT, 1, 0};
  assert(d2_priority(stop) < d2_priority(sequence[2]));
  assert(d2_priority(sequence[2]) < d2_priority(scene));
  assert(d2_priority(scene) < d2_priority(shot));
}

int main(void) {
  legacy_client();
  modern_client();
  const unsigned future = D2_CURRENT | D2_CAP_MIX | D2_CAP_SCENE | D2_CAP_SONG;
  const d2_request requests[] = {
      {D2_VOLUME, 255, 0},          {D2_FADE, 128, 1000},
      {D2_SONG, 0, D2_NOW},         {D2_SCENE, 12, D2_NEXT_BAR},
      {D2_JINGLE, 7, D2_NEXT_BEAT}, {D2_LAYERS, 0xaa, D2_NEXT_BAR}};
  const uint32_t expected[] = {0x040000ff, 0x0603e880, 0x10000000,
                               0x1100020c, 0x12000107, 0x130002aa};
  for (unsigned i = 0; i < sizeof requests / sizeof requests[0]; ++i) {
    uint32_t w = 42;
    assert(d2_encode(D2_CURRENT, requests[i], &w) == SV_UNSUPPORTED && w == 42);
    assert(d2_encode(future, requests[i], &w) == SV_OK && w == expected[i]);
  }
  uint32_t w = 42;
  assert(d2_encode(D2_MULTI_CAPS, (d2_request){D2_SONG, 7, D2_NOW}, &w) ==
         SV_OK);
  assert(w == 0x10000007);
  assert(d2_encode(D2_MULTI_CAPS, (d2_request){D2_SONG, 8, D2_NOW}, &w) ==
         SV_BAD_COMMAND);
  assert(d2_encode(D2_MULTI_CAPS, (d2_request){D2_SONG, 1, D2_NEXT_BEAT}, &w) ==
         SV_UNSUPPORTED);
  w = 42;
  const d2_request invalid[] = {{D2_PLAY, 1, 0},       {D2_EFFECT, 21, 0},
                                {D2_VOLUME, 256, 0},   {D2_FADE, 0, 0},
                                {D2_FADE, 255, 65536}, {D2_SONG, 0, 3},
                                {D2_STOP, 0, 1}};
  for (unsigned i = 0; i < sizeof invalid / sizeof invalid[0]; ++i)
    assert(d2_encode(future, invalid[i], &w) == SV_BAD_COMMAND && w == 42);
  assert(d2_encode(future, (d2_request){255, 0, 0}, &w) == SV_UNSUPPORTED);
  puts("PASS D2 legacy words, feature gates, validation, priority and FIFO "
       "retry");
}

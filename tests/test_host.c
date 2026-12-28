#include "soundv_host.h"
#include <assert.h>
#include <stdio.h>

static unsigned reads, stops, starts, transfers, sends;
static uint32_t state;
static unsigned full_reads;

static uint32_t status(void) {
  ++reads;
  if (full_reads) {
    --full_reads;
    return 3;
  }
  return state;
}

static void write_port(unsigned offset, uint32_t value) {
  switch (offset) {
  case 0:
    if (value)
      ++starts;
    else
      ++stops;
    break;
  case 8:
    assert(value == 42 && !full_reads);
    ++sends;
    break;
  case 16:
    assert(value == (transfers == 0 ? 123u : 0u));
    if (++transfers == SV_RAM_WORDS)
      state = 8;
    break;
  default:
    assert(0);
  }
}

int main(void) {
  const sv_io io = {status, write_port};
  const uint32_t image[] = {123};
  state = 1;
  sv_report r = sv_load(&io, image, 1, 5);
  assert(r.result == SV_TIMEOUT && r.stage == SV_HALT && r.status == 1);
  assert(stops == 1 && reads == 6 && !transfers && !starts);

  state = 0;
  r = sv_load(&io, image, SV_RAM_WORDS + 1, 5);
  assert(r.result == SV_BAD_IMAGE && !transfers && !starts);

  r = sv_load(&io, image, 1, 5);
  assert(r.result == SV_FAULT && r.stage == SV_UPLOAD && r.status == 8);
  assert(r.words == SV_RAM_WORDS && transfers == SV_RAM_WORDS && !starts);

  state = 1;
  full_reads = 5;
  reads = 0;
  r = sv_send(&io, 42, 5);
  assert(r.result == SV_OK && sends == 1 && reads == 6);
  puts("PASS host polling limits, upload checks and single command delivery");
}

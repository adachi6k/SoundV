#include "player.h"

static volatile uint32_t *const port = (volatile uint32_t *)0x10000200;
static uint32_t read_status(void) { return port[1]; }
static void write_word(unsigned offset, uint32_t value) {
  port[offset / 4] = value;
}
const sv_io board_io = {read_status, write_word};

enum { RETRIES = 16000 };

static sv_report start(const sv_io *io, const uint32_t *image) {
  sv_report r;
  if (image) {
    // sv_load stops the CPU, writes 3536 words plus 560 zeros, and checks
    // fault before writing CONTROL=1.
    r = sv_load(io, image, GAME_WORDS, RETRIES);
  } else {
    io->write(0, 0);
    io->write(0, 1);
    r = (sv_report){SV_OK, SV_START, 0, 0};
  }
  if (r.result == SV_OK)
    r = sv_wait_playing(io, RETRIES);
  if (r.result == SV_OK)
    r = sv_send(io, SV_PLAY, RETRIES);
  return r;
}

// Store each field explicitly so a freestanding host need not link memcpy.
static void record(game_log *log, const sv_report *r) {
  volatile sv_report *saved = &log->failures[log->count];
  saved->stage = r->stage;
  saved->words = r->words;
  saved->status = r->status;
  saved->result = r->result;
  ++log->count;
}

sv_result play_game(const sv_io *io, const uint32_t *image,
                    const uint32_t *known_good, game_log *log) {
  log->count = 0;
  if (!known_good)
    return SV_BAD_IMAGE;
  sv_report r = start(io, image);
  if (r.result == SV_OK)
    return SV_OK;
  record(log, &r);
  r = start(io, known_good);
  if (r.result != SV_OK) {
    record(log, &r);
    io->write(0, 0);
  }
  return r.result;
}

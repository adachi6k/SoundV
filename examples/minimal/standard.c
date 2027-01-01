#include "standard.h"

static volatile uint32_t *const port = (volatile uint32_t *)0x10000200;
static uint32_t read_status(void) { return port[1]; }
static void write_word(unsigned offset, uint32_t value) {
  port[offset / 4] = value;
}
const sv_io audio_io = {read_status, write_word};

sv_report audio_command(const sv_io *io, sv_request request) {
  return sv_try_send(io, SV_SCENE_CAPS, request);
}

sv_result start_audio(const sv_io *io, const uint32_t *image,
                      const uint32_t *known_good, audio_log *log) {
  enum { RETRIES = 16000 };
  log->count = 0;
  if (!image || !known_good)
    return SV_BAD_IMAGE;

  for (;;) {
    sv_report r = sv_load(io, image, SV_RAM_WORDS, RETRIES);
    if (r.result == SV_OK)
      r = sv_wait_playing(io, RETRIES);
    if (r.result == SV_OK)
      r = audio_command(io, (sv_request){SV_OP_PLAY, 0, 0});
    if (r.result == SV_OK)
      return SV_OK;

    // Capture the report before CONTROL clears the sticky fault.
    log->failures[log->count++] = r;
    if (log->count == 2) {
      io->write(0, 0);
      return r.result;
    }
    image = known_good;
  }
}

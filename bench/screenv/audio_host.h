#include "images.h"
#define SV_RAM_KIB 16
#include "soundv_host.h"

static volatile uint32_t *const sound = (volatile uint32_t *)0x10000200;
static uint32_t audio_status(void) { return sound[1]; }
static void audio_write(unsigned offset, uint32_t value) {
  sound[offset / 4] = value;
}

static const sv_io audio_io = {audio_status, audio_write};
enum { AUDIO_RETRIES = 4096 };
// Preserve the first failure for inspection even after CONTROL clears fault.
static volatile sv_report audio_error;

static void audio_check(sv_report r) {
  if (r.result != SV_OK) {
    audio_error.stage = r.stage;
    audio_error.words = r.words;
    audio_error.status = r.status;
    audio_error.result = r.result;
    audio_write(0, 0);
  }
}

static void load(const uint32_t *image, unsigned words, unsigned mode) {
  sv_report r = sv_load(&audio_io, image, words, AUDIO_RETRIES);
  if (r.result == SV_OK)
    r = sv_send(&audio_io, mode, AUDIO_RETRIES);
  if (r.result == SV_OK)
    r = sv_wait_playing(&audio_io, AUDIO_RETRIES);
  audio_check(r);
}

static void audio_boot(void) {
  audio_error.result = SV_OK;
  load(pcm_image, sizeof pcm_image / 4, 1);
}

static void audio_frame(unsigned frame) {
  if (audio_error.result != SV_OK)
    return;
  if (frame == 0)
    load(combo_image, sizeof combo_image / 4, 2);
  else
    audio_check(sv_send(&audio_io, frame == 1 ? 4 : 31, AUDIO_RETRIES));
}

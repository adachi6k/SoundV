#pragma once
#include "soundv.h"

#if SV_RAM_KIB != 32
#error "The standard image requires 32 KiB"
#endif

typedef struct {
  unsigned count;
  sv_report failures[2];
} audio_log;

#ifdef __cplusplus
extern "C" {
#endif
extern const sv_io audio_io;
// Supply checked, complete 8,192-word images for the 32 KiB scene firmware.
sv_result start_audio(const sv_io *io, const uint32_t *image,
                      const uint32_t *known_good, audio_log *log);
sv_report audio_command(const sv_io *io, sv_request request);
#ifdef __cplusplus
}
#endif

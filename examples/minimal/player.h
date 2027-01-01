#pragma once
#include "game_audio.h"
#ifndef SV_RAM_KIB
#define SV_RAM_KIB 16
#endif
#include "soundv_host.h"
#if SV_RAM_KIB != 16
#error "The legacy game example expects a 16 KiB RAM"
#endif

enum { GAME_WORDS = (SV_ENGINE_BYTES + sizeof(SoundBank)) / 4 };

typedef struct {
  unsigned count;
  sv_report failures[2];
} game_log;

#ifdef __cplusplus
extern "C" {
#endif
extern const sv_io board_io;
// Use a null image to restart a previously loaded game without uploading.
sv_result play_game(const sv_io *io, const uint32_t *image,
                    const uint32_t *known_good, game_log *log);
#ifdef __cplusplus
}
#endif

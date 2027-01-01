#pragma once
#include "soundv_host.h"
#include <stddef.h>

// SVI1. Supply the expected generation and actual hardware capabilities
// independently. Never derive them from the file being checked.
enum {
  SV_GAME_V1 = 1,
  SV_D2_V1 = 2,
  SV_ISA_SMALL = 3,      // RV32I, Zmmul
  SV_ISA_SMALL_DSP = 63, // plus Zba, Zicond, Zilx 0.9, P5 0.61
  SV_HEADER_BYTES = 40
};

static inline uint32_t sv_le32(const uint8_t *p) {
  return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 |
         (uint32_t)p[3] << 24;
}

static inline uint32_t sv_crc32(const uint8_t *p, size_t len) {
  uint32_t crc = 0xffffffffu;
  while (len--) {
    crc ^= *p++;
    for (unsigned i = 0; i < 8; ++i)
      crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0u);
  }
  return ~crc;
}

// Validate before touching the port. Keep the bytes immutable through upload.
static inline int sv_image_valid(const uint8_t *file, size_t size,
                                 unsigned generation, unsigned available) {
  const unsigned bytes = SV_RAM_WORDS * 4;
  if (!file || size != SV_HEADER_BYTES + bytes)
    return 0;
  unsigned required, offset, bank;
  if (generation == SV_GAME_V1) {
    required = SV_ISA_SMALL;
    offset = 4096;
    bank = 10048;
  } else if (generation == SV_D2_V1 && SV_RAM_KIB == 32) {
    required = SV_ISA_SMALL_DSP;
    offset = 6144;
    bank = 25624;
  } else
    return 0;
  if ((available & required) != required || sv_le32(file) != 0x31495653u ||
      sv_le32(file + 4) != generation || sv_le32(file + 8) != bytes ||
      sv_le32(file + 12) != required || sv_le32(file + 16) != 0x80000000u ||
      sv_le32(file + 20) != offset || sv_le32(file + 24) != bank ||
      sv_le32(file + 28) != SV_RAM_WORDS ||
      sv_le32(file + 36) != sv_crc32(file, 36))
    return 0;
  const uint8_t *payload = file + SV_HEADER_BYTES;
  for (unsigned i = offset + bank; i < bytes; ++i)
    if (payload[i])
      return 0;
  return sv_le32(file + 32) == sv_crc32(payload, bytes);
}

static inline sv_report sv_load_image(const sv_io *io, const uint8_t *file,
                                      size_t size, unsigned generation,
                                      unsigned available, unsigned polls) {
  if (!sv_image_valid(file, size, generation, available)) {
    sv_report bad = {SV_BAD_IMAGE, SV_VALIDATE, 0, 0};
    return bad;
  }
  sv_report r = sv_halt(io, polls);
  if (r.result != SV_OK)
    return r;
  for (unsigned i = 0; i < SV_RAM_WORDS; ++i)
    io->write(16, sv_le32(file + SV_HEADER_BYTES + 4 * i));
  return sv_start_uploaded(io, SV_RAM_WORDS);
}

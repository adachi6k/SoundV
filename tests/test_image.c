#include "soundv_image.h"
#include <assert.h>
#include <stdio.h>

static unsigned accesses, words, starts, fault;
static uint32_t state;
static const uint8_t *payload;
static uint32_t status(void) {
  ++accesses;
  return state;
}
static void write_port(unsigned offset, uint32_t data) {
  ++accesses;
  if (offset == 16) {
    assert(words < SV_RAM_WORDS && data == sv_le32(payload + 4 * words));
    if (++words == SV_RAM_WORDS && fault)
      state = 8;
  } else {
    assert(offset == 0);
    if (data) {
      assert(data == 1 && !state && words == SV_RAM_WORDS);
      ++starts;
    } else
      words = 0;
    state = data;
  }
}
static const sv_io io = {status, write_port};
static uint8_t storage[32768 + SV_HEADER_BYTES + 2];
static uint8_t *file = storage + 1;
static size_t read_case(const char *path) {
  FILE *f = fopen(path, "rb");
  assert(f);
  size_t len = fread(file, 1, sizeof storage - 1, f);
  assert(!ferror(f) && fgetc(f) == EOF);
  fclose(f);
  return len;
}
static void reject(const uint8_t *data, size_t len, unsigned gen,
                   unsigned isa) {
  unsigned before = accesses;
  sv_report r = sv_load_image(&io, data, len, gen, isa, 4);
  assert(r.result == SV_BAD_IMAGE && r.stage == SV_VALIDATE && !r.words);
  assert(accesses == before);
}
static void exercise(const char *profile, unsigned gen, unsigned isa) {
  char path[128];
  const char *cases[] = {"short", "long",   "magic",   "generation", "capacity",
                         "isa",   "entry",  "offset",  "length",     "words",
                         "crc",   "header", "corrupt", "tail"};
  for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
    snprintf(path, sizeof path, "build/images/%s/%s.svi", profile, cases[i]);
    size_t len = read_case(path);
    reject(file, len, gen, isa);
  }
  snprintf(path, sizeof path, "build/images/%s.svi", profile);
  size_t len = read_case(path);
  payload = file + SV_HEADER_BYTES;
  reject(NULL, len, gen, isa);
  reject(payload, len - SV_HEADER_BYTES, gen, isa);
  reject(file, len, gen == SV_GAME_V1 ? SV_D2_V1 : SV_GAME_V1,
         SV_ISA_SMALL_DSP);
  for (unsigned bit = 1; bit <= isa; bit <<= 1)
    reject(file, len, gen, isa & ~bit);
  fault = 1;
  unsigned before = starts;
  sv_report r = sv_load_image(&io, file, len, gen, isa, 4);
  assert(r.result == SV_FAULT && r.stage == SV_UPLOAD && r.status == 8 &&
         r.words == SV_RAM_WORDS && starts == before);
  fault = 0;
  r = sv_load_image(&io, file, len, gen, isa, 4);
  assert(r.result == SV_OK && starts == before + 1 && r.words == SV_RAM_WORDS);
  reject(file, len - 1, gen, isa);
  assert(state == 1);
}
int main(void) {
  assert(sv_crc32((const uint8_t *)"123456789", 9) == 0xcbf43926u);
  size_t len = read_case(SV_RAM_KIB == 16 ? "build/images/game32.svi"
                                          : "build/images/game16.svi");
  reject(file, len, SV_GAME_V1, SV_ISA_SMALL);
  exercise(SV_RAM_KIB == 16 ? "game16" : "game32", SV_GAME_V1, SV_ISA_SMALL);
  if (SV_RAM_KIB == 32)
    exercise("d2", SV_D2_V1, SV_ISA_SMALL_DSP);
  printf("PASS SVI1 %u words, preflight, fault and reload\n", SV_RAM_WORDS);
}

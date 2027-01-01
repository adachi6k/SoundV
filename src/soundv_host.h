#pragma once
#include <stdint.h>

// Single writer. Each access must complete in order, including posted writes.
typedef struct {
  uint32_t (*status)(void);
  void (*write)(unsigned byte_offset, uint32_t value);
} sv_io;

typedef enum {
  SV_OK,
  SV_STOPPED,
  SV_FULL,
  SV_FAULT,
  SV_TIMEOUT,
  SV_BAD_IMAGE,
  SV_RUNNING
} sv_result;

typedef enum { SV_HALT, SV_UPLOAD, SV_START, SV_COMMAND, SV_PLAYBACK, SV_VALIDATE } sv_stage;

typedef struct {
  sv_result result;
  sv_stage stage;
  unsigned words; // Upload writes attempted, including padding.
  uint32_t status;
} sv_report;

// Match soundv.RAM_KIB at compile time. The port does not report capacity.
#ifndef SV_RAM_KIB
#define SV_RAM_KIB 16
#endif
#if SV_RAM_KIB != 16 && SV_RAM_KIB != 32
#error "SV_RAM_KIB must be 16 or 32"
#endif
enum { SV_RAM_WORDS = SV_RAM_KIB * 256 };

static inline sv_result sv_command_status(uint32_t status) {
  if (status & 8)
    return SV_FAULT;
  if (!(status & 1))
    return SV_STOPPED;
  return status & 2 ? SV_FULL : SV_OK;
}

// Check before CONTROL clears the sticky fault. Also usable after a streamed
// upload. The caller owns the transfer count and the image integrity check.
static inline sv_report sv_start_uploaded(const sv_io *io, unsigned words) {
  sv_report r = {SV_OK, SV_UPLOAD, words, io->status()};
  if (r.status & 8)
    r.result = SV_FAULT;
  else if (r.status & 1)
    r.result = SV_RUNNING;
  else if (!words || words > SV_RAM_WORDS)
    r.result = SV_BAD_IMAGE;
  else {
    io->write(0, 1);
    r.stage = SV_START;
    r.status = io->status();
    if (r.status & 8)
      r.result = SV_FAULT;
    else if (!(r.status & 1))
      r.result = SV_STOPPED;
  }
  return r;
}

static inline sv_report sv_halt(const sv_io *io, unsigned polls) {
  sv_report r = {SV_OK, SV_HALT, 0, 0};
  io->write(0, 0);
  do {
    r.status = io->status();
    if (r.status & 8) {
      r.result = SV_FAULT;
      return r;
    }
    if (!(r.status & 1))
      break;
    if (!polls) {
      r.result = SV_TIMEOUT;
      return r;
    }
    --polls;
  } while (1);
  return r;
}

static inline sv_report sv_load(const sv_io *io, const uint32_t *image,
                                unsigned words, unsigned polls) {
  sv_report r = sv_halt(io, polls);
  if (r.result != SV_OK)
    return r;
  if (!image || !words || words > SV_RAM_WORDS) {
    r.stage = SV_UPLOAD;
    r.result = SV_BAD_IMAGE;
    return r;
  }
  for (unsigned i = 0; i < SV_RAM_WORDS; ++i)
    io->write(16, i < words ? image[i] : 0);
  return sv_start_uploaded(io, SV_RAM_WORDS);
}

// One immediate check plus at most retries additional status reads.
// A zero-retry command reports SV_FULL without writing to the FIFO.
static inline sv_report sv_send(const sv_io *io, uint32_t command,
                                unsigned retries) {
  sv_report r = {SV_OK, SV_COMMAND, 0, 0};
  unsigned left = retries;
  for (;;) {
    r.status = io->status();
    r.result = sv_command_status(r.status);
    if (r.result != SV_FULL)
      break;
    if (!left) {
      if (retries)
        r.result = SV_TIMEOUT;
      return r;
    }
    --left;
  }
  if (r.result == SV_OK)
    io->write(8, command);
  return r;
}

static inline sv_report sv_wait_playing(const sv_io *io, unsigned retries) {
  sv_report r = {SV_OK, SV_PLAYBACK, 0, 0};
  for (;;) {
    r.status = io->status();
    if (r.status & 8)
      r.result = SV_FAULT;
    else if (!(r.status & 1))
      r.result = SV_STOPPED;
    else if (r.status & 4)
      return r;
    else if (!retries)
      r.result = SV_TIMEOUT;
    else {
      --retries;
      continue;
    }
    return r;
  }
}

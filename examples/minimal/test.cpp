#include "Vwatch.h"
#include "standard.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <fstream>

extern "C" int reference_init(const uint32_t *);
extern "C" void reference_command(uint32_t);
extern "C" uint32_t reference_frame();

static Vwatch dut;
static constexpr uint32_t base = 0x10000200;
static bool observe;
static unsigned uploads, starts, inject, silent, heard, frames, writes;
static std::deque<uint32_t> pcm, commands;

static void require(bool ok, const char *reason) {
  if (!ok) {
    fprintf(stderr, "%s\n", reason);
    exit(1);
  }
}

static void tick(unsigned offset = 4, bool write = false, uint32_t value = 0) {
  dut.addr = base + offset;
  dut.write_en = write;
  dut.wdata = value;
  dut.clk = 0;
  dut.eval();
  dut.clk = 1;
  dut.eval();
  if (!observe)
    return;
  if (dut.taken) {
    require(!commands.empty() && dut.word == commands.front(), "command order");
    reference_command(dut.word);
    commands.pop_front();
  }
  if (dut.pushed)
    pcm.push_back(reference_frame());
  if (dut.valid) {
    uint32_t sample = (uint32_t(dut.right) << 16) | dut.left;
    require(!pcm.empty() && pcm.front() == sample, "C/RTL PCM mismatch");
    pcm.pop_front();
    ++frames;
    if (!writes) {
      require(!sample, "unexpected audio before PLAY");
      ++silent;
    } else if (sample && !heard) {
      heard = 1;
      printf("First PCM L=%d R=%d\n", (int16_t)dut.left, (int16_t)dut.right);
    }
  }
}

static uint32_t status() {
  tick();
  return dut.rdata;
}

static void write_port(unsigned offset, uint32_t value) {
  if (!offset && value)
    ++starts;
  if (offset == 8) {
    if (!writes) {
      // Delay PLAY to observe valid silent frames at the pins.
      for (int i = 0; i < 2000; ++i)
        tick();
      require(silent >= 3, "missing valid silence");
    }
    ++writes;
    commands.push_back(value);
  }
  tick(offset, true, value);
  if (offset == 16 && ++uploads % SV_RAM_WORDS == 0 && inject) {
    --inject;
    tick(16, true, 0); // Deliberate overflow before CONTROL start.
  }
}

static void wait_frames(unsigned count) {
  unsigned until = frames + count;
  for (unsigned i = 0; frames < until && i < count * 563; ++i)
    tick();
  require(frames == until && status() == 5 && commands.empty(),
          "playback stalled, FIFO fault or command not consumed");
}

int main() {
  const sv_io io = {status, write_port};
  std::array<uint32_t, SV_RAM_WORDS> image;
  std::ifstream f("build/standard/soundv.bin", std::ios::binary);
  require(f.read(reinterpret_cast<char *>(image.data()), sizeof image) &&
              f.peek() == EOF && reference_init(image.data()),
          "expected complete 32 KiB image with songs 0 and 1");
  dut.rst = 1;
  for (int i = 0; i < 8; ++i)
    tick();
  dut.rst = 0;
  require(!status() &&
              sv_load(&io, image.data(), SV_RAM_WORDS, 0).result == SV_OK &&
              sv_wait_playing(&io, 0).result == SV_TIMEOUT,
          "bounded wait");

  starts = 0;
  audio_log log{};
  inject = 2;
  require(start_audio(&io, image.data(), image.data(), &log) == SV_FAULT &&
              log.count == 2 && !starts && !status(),
          "failed to stop after two bad uploads");
  uploads = 0;
  observe = true;
  inject = 1;
  require(start_audio(&io, image.data(), image.data(), &log) == SV_OK &&
              log.count == 1 && starts == 1 && uploads == 2 * SV_RAM_WORDS,
          "recovery failed");
  auto r = log.failures[0];
  require(r.result == SV_FAULT && r.stage == SV_UPLOAD &&
              r.words == SV_RAM_WORDS && r.status == 8,
          "missing upload diagnostics");
  wait_frames(256);
  require(heard, "missing notes");

  auto send = [&](sv_request q) {
    require(audio_command(&io, q).result == SV_OK, "command rejected");
  };
  // Only opt in after identifying the exact image under test.
  auto room = [&](unsigned value) {
    sv_request q{SV_OP_ROOM, value, 0};
    require(audio_command(&io, q).result == SV_UNSUPPORTED,
            "base capabilities accepted room selection");
    require(sv_try_send(&io, SV_SCENE_CAPS | SV_CAP_ROOM, q).result == SV_OK,
            "room selection rejected");
  };
  room(SV_UNDERGROUND);
  wait_frames(4608);
  room(SV_OUTDOORS);
  wait_frames(1056);
  send({SV_OP_PAUSE, 0, 0});
  wait_frames(24);
  send({SV_OP_RESUME, 0, 0});
  wait_frames(24);
  send({SV_OP_SCENE, 1, SV_NOW});
  wait_frames(64);
  send({SV_OP_EFFECT, SV_WARNING, 0});
  wait_frames(64);
  send({SV_OP_STOP, 0, 0});
  wait_frames(64);

  // Fill the queue in a single production interval. A rejected request
  // must leave the write count unchanged. Retry once after draining.
  for (int i = 0; !dut.pushed && i < 2000; ++i)
    tick();
  require(dut.pushed, "missing mixer write");
  for (int i = 0; i < 4; ++i)
    send({SV_OP_PAUSE, 0, 0});
  auto before = writes;
  sv_request retry{SV_OP_STOP, 0, 0};
  require(audio_command(&io, retry).result == SV_FULL && writes == before,
          "unexpected write on full FIFO");
  wait_frames(24);
  send(retry);
  wait_frames(24);
  printf("PASS %u stereo frames, room, scene, warning, retry and recovery\n", frames);
}

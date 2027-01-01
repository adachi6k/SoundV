// Exercise the host interface without observing any internal RTL signals.
#include "../src/game_audio.h"
#include "../src/soundv_host.h"
#include "Vsoundv.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>

static Vsoundv dut;
static std::array<uint32_t, 4096> image;

static void check(bool ok, const char *message) {
  if (!ok) {
    fprintf(stderr, "%s (status=%x)\n", message, dut.status);
    exit(1);
  }
}

static void cycle(int offset = -1, uint32_t value = 0) {
  dut.host_we = offset >= 0;
  dut.host_addr = offset & 31;
  dut.host_wdata = value;
  dut.clk = 0;
  dut.eval();
  dut.clk = 1;
  dut.eval();
}

static void restart(bool reload) {
  cycle(0, 0);
  check(!dut.status && !dut.sample_valid && !dut.sample, "CONTROL stop");
  for (int i = 0; i < 600; ++i) {
    cycle();
    check(!dut.sample_valid && !dut.sample, "PCM while stopped");
  }
  if (reload)
    for (auto word : image)
      cycle(16, word);
  check(dut.status == 0, "upload failed");
  cycle(0, 1);
}

static std::vector<uint32_t> listen(bool silent, bool after_run = false) {
  std::vector<uint32_t> frames;
  int previous = -1;
  unsigned audible = 0;
  std::ifstream reference("build/game/demo.raw", std::ios::binary);
  for (int i = 0; i < 16000; ++i) {
    cycle();
    check(!(dut.status & 8), "unexpected fault");
    if (dut.sample_valid) {
      if (after_run && frames.empty())
        printf("First game PCM %d clocks after RUN\n", i + 1);
      frames.push_back(dut.sample);
      if (previous >= 0)
        check(i - previous == 562 || i - previous == 563,
              "27 MHz PCM interval");
      previous = i;
      if (dut.sample || audible) {
        uint32_t expected;
        check(bool(reference.read(reinterpret_cast<char *>(&expected), 4)),
              "demo.raw");
        check((dut.sample & 65535) == (expected & 65535), "left PCM");
        check((dut.sample >> 16) == (expected >> 16), "right PCM");
        ++audible;
      }
    }
  }
  check(frames.size() >= 20, "missing PCM");
  check(silent ? !audible : audible >= 8,
        silent ? "audio before PLAY" : "silent PLAY");
  return frames;
}

static unsigned reads;
static uint32_t status() {
  ++reads;
  cycle();
  return dut.status;
}
static void write_port(unsigned offset, uint32_t value) {
  cycle(offset, value);
}
static const sv_io port = {status, write_port};

static void recover() {
  auto r = sv_load(&port, image.data(),
                   (SV_ENGINE_BYTES + sizeof(SoundBank)) / 4, 32);
  check(r.result == SV_OK && r.words == 4096, "game reload");
  check(sv_wait_playing(&port, 16000).result == SV_OK, "game startup");
  listen(true);
  check(sv_send(&port, SV_PLAY, 32).result == SV_OK, "game PLAY");
  listen(false);
}

static void failures() {
  cycle(0, 0);
  check(sv_send(&port, SV_PLAY, 32).result == SV_STOPPED, "stopped command");
  for (auto word : image)
    cycle(16, word);
  cycle(16, 0);
  auto r = sv_start_uploaded(&port, 4097);
  check(r.result == SV_FAULT && r.stage == SV_UPLOAD && r.words == 4097 &&
            r.status == 8 && dut.status == 8,
        "lost upload fault");
  recover();

  // A firmware loop that never reads commands or writes PCM.
  const uint32_t idle[] = {0x0000006f};
  check(sv_load(&port, idle, 1, 32).result == SV_OK, "idle startup");
  reads = 0;
  r = sv_wait_playing(&port, 64);
  check(r.result == SV_TIMEOUT && r.stage == SV_PLAYBACK && reads == 65,
        "startup timeout");
  recover();

  check(sv_load(&port, idle, 1, 32).result == SV_OK, "idle reload");
  for (int i = 0; i < 4; ++i)
    check(sv_send(&port, i, 0).result == SV_OK, "queue");
  check(sv_send(&port, 4, 0).result == SV_FULL, "full");
  reads = 0;
  r = sv_send(&port, 4, 64);
  check(r.result == SV_TIMEOUT && r.stage == SV_COMMAND && reads == 65 &&
            dut.status == 3,
        "full timeout or unwanted write");
  recover();

  // Write four frames to start the timer, then starve the FIFO.
  const uint32_t starve[] = {0x100000b7, 0x0010a423, 0x0010a423,
                             0x0010a423, 0x0010a423, 0x0000006f};
  check(sv_load(&port, starve, 6, 32).result == SV_OK, "starve startup");
  check(sv_wait_playing(&port, 1000).result == SV_OK, "starve prefill");
  unsigned frames = 0;
  for (int i = 0; i < 4000 && !(dut.status & 8); ++i) {
    cycle();
    frames += dut.sample_valid;
  }
  check(frames == 5 && dut.sample_valid && dut.sample == 0 && dut.status == 13,
        "missing underrun silence or fault");
  reads = 0;
  r = sv_send(&port, SV_PLAY, 64);
  check(r.result == SV_FAULT && r.status == 13 && reads == 1, "sticky fault");
  check(sv_wait_playing(&port, 64).result == SV_FAULT, "fault before playing");
  recover();
  puts("PASS upload overflow, unresponsive firmware, full FIFO, underrun and "
       "recovery");
}

static void multiply(const char *path) {
  std::ifstream file(path, std::ios::binary);
  check(bool(file), "missing CPU probe");
  cycle(0, 0);
  uint32_t word;
  while (file.read(reinterpret_cast<char *>(&word), sizeof word))
    cycle(16, word);
  check(file.eof() && !file.gcount() && !dut.status, "CPU probe upload");
  cycle(0, 1);
  unsigned frames = 0;
  for (int i = 0; i < 6000; ++i) {
    cycle();
    check(!(dut.status & 8), "CPU probe fault");
    if (dut.sample_valid) {
      check(dut.sample == 0x7fffffeb, "CPU probe multiply result");
      ++frames;
    }
  }
  check(frames >= 4, "missing CPU probe result");
  puts("PASS CPU probe multiply and RAM, PCM 7fffffeb");
}

int main(int argc, char **argv) {
  check(argc == 2, "expected CPU probe path");
  std::ifstream file("build/game/game.bin", std::ios::binary);
  check(bool(file.read(reinterpret_cast<char *>(image.data()),
                       SV_ENGINE_BYTES + sizeof(SoundBank))),
        "game.bin");
  dut.rst = 1;
  for (int i = 0; i < 8; ++i)
    cycle();
  dut.rst = 0;
  multiply(argv[1]);
  std::vector<uint32_t> intro;
  for (bool reload : {true, false, true}) {
    restart(reload);
    listen(true, true);
    cycle(8, SV_PLAY);
    auto frames = listen(false);
    if (intro.empty())
      intro = frames;
    check(frames == intro, "intro changed across restart");
  }
  puts("PASS silent boot, warm restart, reload and PLAY");
  failures();
  dut.final();
}

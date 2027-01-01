// Exercise the host interface without observing any internal RTL signals.
#include "../src/game_audio.h"
#include "../src/soundv_image.h"
#include "Vsoundv.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>

static Vsoundv dut;
static constexpr unsigned words = SV_RAM_WORDS;
static std::array<uint32_t, words> image;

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

static std::array<uint8_t, SV_HEADER_BYTES + 4 * words> package;

static void recover() {
  auto r = sv_load_image(&port, package.data(), package.size(), SV_GAME_V1,
                         TEST_DUAL ? SV_ISA_SMALL_DSP : SV_ISA_SMALL, 32);
  check(r.result == SV_OK && r.words == words, "game reload");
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
  auto r = sv_start_uploaded(&port, words + 1);
  check(r.result == SV_FAULT && r.stage == SV_UPLOAD && r.words == words + 1 &&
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

// Verify ownership and address decoding through the public host interface.
static void boundaries() {
  constexpr unsigned bytes = words * 4;
  constexpr uint32_t loop = 0x0000006f;
  std::array<uint32_t, words> full{};
  full.front() = loop;
  full.back() = 0x12345678;
  auto report = sv_load(&port, full.data(), words, 32);
  check(report.result == SV_OK && report.words == words, "full host transfer");
  cycle(0, 0);
  cycle(12, bytes);
  check(dut.status == 8, "one-past-end offset");
  cycle(0, 0);
  cycle(12, bytes - 4);
  cycle(16, full.back());
  check(!dut.status, "last word rejected");
  cycle(16, 0);
  check(dut.status == 8, "cursor wrapped");

  // Execute from the second half, read the last word and emit it four times.
  // A warm reset must preserve both RAM ports' contents.
  cycle(0, 0);
  cycle(16, bytes == 32768 ? 0x0000406f : 0x0000206f); // jal x0, bytes/2
  cycle(12, bytes / 2);
  cycle(16, 0x800002b7 + bytes); // lui t0, first address past RAM
  cycle(16, 0xffc2a303);         // lw t1, -4(t0)
  cycle(16, 0x100003b7);         // lui t2, 0x10000
  for (int i = 0; i < 4; ++i)
    cycle(16, 0x0063a423); // sw t1, 8(t2)
  cycle(16, loop);
  for (int attempt = 0; attempt < 2; ++attempt) {
    cycle(0, 1);
    int seen = 0;
    for (int i = 0; i < 3000 && seen < 4; ++i) {
      cycle();
      check(!(dut.status & 8), "high address fault");
      if (dut.sample_valid) {
        check(dut.sample == 0x12345678, "high word aliased or overwritten");
        ++seen;
      }
    }
    check(seen == 4, "high code did not run");
    dut.rst = 1;
    cycle(16, 0);
    check(!dut.status && !dut.sample_valid, "reset while running");
    dut.rst = 0;
  }

  cycle(16, loop);
  cycle(0, 1);
  cycle(12, bytes - 4);
  check(dut.status == 9, "running seek accepted");
  cycle(0, 1);
  cycle(16, 0);
  check(dut.status == 9, "running upload accepted");

  // Sweep six nearby words so exactly one byte store overlaps a fetch.
  // In 32 KiB mode, repeat at the same offsets in the other bank to
  // catch an alias in the physical word comparison.
  if (TEST_DUAL) {
    for (unsigned bank = 0; bank < bytes; bank += 16384) {
      int hits = 0;
      for (unsigned j = 2; j < 8; ++j) {
        cycle(0, 0);
        cycle(16, 0x800002b7 + bank); // lui t0, target bank
        cycle(16, 0x00028023 | ((4 * j + 1) << 7)); // sb zero, offset(t0)
        for (int i = 0; i < 15; ++i)
          cycle(16, 0x00001037); // harmless even with byte 1 cleared
        cycle(16, loop);
        cycle(0, 1);
        for (int i = 0; i < 40; ++i)
          cycle();
        hits += (dut.status & 8) != 0;
      }
      check(hits == (bank == 0 ? 1 : 0), "collision or bank alias");
    }
  }

  // Illegal fetch, load and store just beyond the configured RAM.
  for (uint32_t op : {0x00028067u, 0x0002a303u, 0x0002a023u}) {
    cycle(0, 0);
    cycle(16, 0x800002b7 + bytes);
    cycle(16, op);
    cycle(16, loop);
    cycle(0, 1);
    for (int i = 0; i < 48; ++i)
      cycle();
    check(dut.status == 9, "missing out-of-range fault");
  }
  cycle(0, 0);
  printf("PASS %u words, ownership, upper-half execution, reset and bounds\n", words);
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
  check(argc == 3, "expected CPU probe and SVI1 paths");
  std::ifstream wrapped(argv[2], std::ios::binary);
  check(wrapped.read(reinterpret_cast<char *>(package.data()), package.size()) &&
            wrapped.peek() == EOF, "game SVI1 length");
  std::ifstream file("build/game/game.bin", std::ios::binary);
  check(bool(file.read(reinterpret_cast<char *>(image.data()),
                       SV_ENGINE_BYTES + sizeof(SoundBank))),
        "game.bin");
  dut.rst = 1;
  for (int i = 0; i < 8; ++i)
    cycle();
  dut.rst = 0;
  boundaries();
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

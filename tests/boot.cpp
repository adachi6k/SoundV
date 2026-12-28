// Exercise the host interface without observing any internal RTL signals.
#include "../src/game_audio.h"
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
  if (reload)
    for (auto word : image)
      cycle(16, word);
  check(dut.status == 0, "upload failed");
  cycle(0, 1);
}

static std::vector<uint32_t> listen(bool silent) {
  std::vector<uint32_t> frames;
  bool audible = false;
  for (int i = 0; i < 16000; ++i) {
    cycle();
    check(!(dut.status & 8), "unexpected fault");
    if (dut.sample_valid) {
      frames.push_back(dut.sample);
      audible |= dut.sample != 0;
    }
  }
  check(frames.size() >= 20, "missing PCM");
  check(silent ? !audible : audible,
        silent ? "audio before PLAY" : "silent PLAY");
  return frames;
}

int main() {
  std::ifstream file("build/game/game.bin", std::ios::binary);
  check(bool(file.read(reinterpret_cast<char *>(image.data()),
                       SV_ENGINE_BYTES + sizeof(SoundBank))),
        "game.bin");
  dut.rst = 1;
  for (int i = 0; i < 8; ++i)
    cycle();
  dut.rst = 0;
  std::vector<uint32_t> intro;
  for (bool reload : {true, false, true}) {
    restart(reload);
    listen(true);
    cycle(8, SV_PLAY);
    auto frames = listen(false);
    if (intro.empty())
      intro = frames;
    check(frames == intro, "intro changed across restart");
  }
  puts("PASS silent boot, warm restart, reload and PLAY");
}

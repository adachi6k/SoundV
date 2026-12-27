#include "Vsound.h"
#include <cstdio>
#include <deque>
#include <fstream>
extern "C" {
#include "../../src/game_audio.h"
}
int main() {
  Vsound s;
  std::ifstream file("build/game/game.bin", std::ios::binary);
  uint32_t image[4096] = {};
  SoundBank b;
  file.read(reinterpret_cast<char *>(image), SV_ENGINE_BYTES + sizeof b);
  if (!file)
    return 2;
  std::memcpy(&b, image + SV_ENGINE_BYTES / 4, sizeof b);
  auto clock = [&](int addr = -1, unsigned data = 0) {
    s.host_we = addr >= 0;
    s.host_addr = addr & 31;
    s.host_wdata = data;
    s.clk = 0;
    s.eval();
    s.clk = 1;
    s.eval();
  };
  s.rst = 1;
  for (int i = 0; i < 10; ++i)
    clock();
  s.rst = 0;
  for (auto word : image)
    clock(16, word);
  clock(0, 1);
  game_command(SV_VOLUME | 224);
  struct Event {
    int cycle;
    unsigned cmd;
  };
  const Event events[] = {
      {0, SV_PLAY},
      {1, SV_EFFECT},
      {2, SV_VOICE | 3},
      {3, SV_VOLUME | 160},
      {280000, SV_EFFECT | 1},
      {500000, SV_PLAY | 1},
      {510000, SV_VOICE | 2},
      {620000, SV_STOP},
      {800000, SV_PLAY},
      {810000, SV_EFFECT | 2},
      {840000, SV_FADE | 2},
      {1200000, SV_VOLUME},
      {1350000, SV_VOLUME | 224},
      {1400000, SV_PLAY},
      {3800000, SV_PLAY | 1},
      {4000000, SV_EFFECT},
      {8500000, SV_PLAY},
      {18700000, SV_VOICE | 2},
      {18700001, SV_EFFECT},
      {18700002, SV_FADE | 4},
  };
  // Replay actual FIFO takes in generation order, not output order.
  unsigned sent = 0, frames = 0, received = 0;
  std::deque<unsigned> expected;
  for (int i = 0; i < 20000000; ++i) {
    if (sent < sizeof events / sizeof *events && events[sent].cycle == i) {
      if (s.status & 2)
        return 3;
      clock(8, events[sent++].cmd);
    } else
      clock();
    if (s.status & 8)
      return 4;
    if (s.sample_valid) {
      if (expected.empty() || expected.front() != s.sample) {
        fprintf(stderr, "frame %u mismatch %08x\n", frames, s.sample);
        return 5;
      }
      expected.pop_front();
      ++frames;
    }
    if (s.cmd_valid) {
      if (received >= sent || events[received++].cmd != s.cmd_data)
        return 7;
      game_command(s.cmd_data);
    }
    if (s.generated)
      expected.push_back(game_frame(&b));
  }
  printf("%u commands, %u frames matched at 27 MHz\n", sent, frames);
  return frames > 35000 && received == sent &&
                 sent == sizeof events / sizeof *events
             ? 0
             : 6;
}

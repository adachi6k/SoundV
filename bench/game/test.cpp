#include "Vsound.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <deque>
#include <fstream>
#include <vector>
extern "C" {
#include "../../src/game_audio.h"
}
int main(int argc, char **argv) {
  const bool soak = argc == 2 && !std::strcmp(argv[1], "--long");
  if (argc != 1 && !soak)
    return 1;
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
    uint64_t cycle;
    unsigned cmd;
  };
  std::vector<Event> events = {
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
  uint64_t limit = 20000000;
  unsigned lengths[2] = {};
  if (soak) {
    events.clear();
    // Use unmodified track lengths and leave time after each wrap for a fade.
    auto cycles = [](uint64_t frames) { return frames * 1125 / 2; };
    uint64_t start = 0;
    for (unsigned song = 0; song < 2; ++song) {
      const auto &track = b.songs[song];
      lengths[song] = (track.end - track.first) * track.ticks;
      events.push_back({start, SV_PLAY | song});
      // Four consecutive host writes, repeated before the effect finishes.
      for (unsigned frame : {128u, 256u, lengths[song] - 128, lengths[song]}) {
        uint64_t t = start + cycles(frame);
        events.push_back({t, SV_EFFECT | 1});
        events.push_back({t + 1, SV_VOLUME | 176});
        events.push_back({t + 2, SV_VOICE | 2});
        events.push_back({t + 3, SV_VOLUME | 224});
      }
      events.push_back({start + cycles(lengths[song] + 256), SV_FADE | 4});
      start += cycles(lengths[song] + 2048);
    }
    limit = start;
  }
  // Replay actual FIFO takes in generation order, not output order.
  unsigned sent = 0, frames = 0, received = 0;
  std::deque<unsigned> expected;
  uint64_t previous = 0;
  unsigned minimum = 8, generated = 0, play_start = 0, wraps = 0;
  unsigned short_gaps = 0, long_gaps = 0;
  for (uint64_t i = 0; i < limit; ++i) {
    if (sent < events.size() && events[sent].cycle == i) {
      if (s.status & 2)
        return 3;
      clock(8, events[sent++].cmd);
    } else
      clock();
    if (s.status & 8) {
      fprintf(stderr,
              "fault at cycle %llu frame %u queued %zu commands %u/%u\n",
              (unsigned long long)i, frames, expected.size(), received, sent);
      return 4;
    }
    if (s.sample_valid) {
      if (expected.empty() || expected.front() != s.sample) {
        fprintf(stderr, "frame %u mismatch %08x\n", frames, s.sample);
        return 5;
      }
      if (frames) {
        if (i - previous == 562)
          ++short_gaps;
        else if (i - previous == 563)
          ++long_gaps;
        else
          return 8;
      }
      previous = i;
      expected.pop_front();
      ++frames;
    }
    if (s.cmd_valid) {
      if (received >= sent || events[received++].cmd != s.cmd_data)
        return 7;
      if (soak && (s.cmd_data & 0xff000000) == SV_PLAY)
        play_start = generated;
      if (soak && (s.cmd_data & 0xff000000) == SV_FADE) {
        if (wraps >= 2 || generated - play_start <= lengths[wraps])
          return 9;
        printf("track %u wrapped after %u frames, fade at %u\n", wraps,
               lengths[wraps], generated - play_start);
        ++wraps;
      }
      game_command(s.cmd_data);
    }
    if (s.generated) {
      ++generated;
      expected.push_back(game_frame(&b));
    }
    if (expected.size() > 8)
      return 10;
    if (s.status & 4)
      minimum = std::min(minimum, unsigned(expected.size()));
    if (soak && s.sample_valid && frames % 240000 == 0) {
      printf("%u frames, FIFO minimum %u, commands %u/%u\n", frames, minimum,
             received, sent);
      fflush(stdout);
    }
  }
  if (!frames || limit - previous > 563 || (soak && wraps != 2))
    return 11;
  printf("cycles %llu FIFO minimum %u underruns 0 gaps 562/563: %u/%u\n",
         (unsigned long long)limit, minimum, short_gaps, long_gaps);
  printf("%u commands, %u frames matched at 27 MHz\n", sent, frames);
  return frames > 35000 && received == sent && sent == events.size() ? 0 : 6;
}

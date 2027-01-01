#include "Vprobe.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>

static void require(bool ok, const char *msg) {
  if (!ok) {
    fprintf(stderr, "%s\n", msg);
    exit(1);
  }
}

int main(int argc, char **argv) {
  require((argc == 6 || argc == 7),
          "image reference events frames fast [period]");
  const bool trace = std::getenv("D2_AUDIT_TRACE") != nullptr;
  Vprobe s;
  std::ifstream image(argv[1], std::ios::binary),
      ref(argv[2], std::ios::binary), events(argv[3]);
  uint32_t data[8192];
  require(image.read((char *)data, sizeof data) && image.peek() == EOF && ref &&
              events,
          "input");
  unsigned frames = std::stoul(argv[4]);
  s.fast = std::stoi(argv[5]);
  auto cycle = [&](int a = -1, unsigned d = 0) {
    s.host_we = a >= 0;
    s.host_addr = a & 31;
    s.host_wdata = d;
    s.clk = 0;
    s.eval();
    s.clk = 1;
    s.eval();
  };
  s.rst = 1;
  for (int j = 0; j < 8; j++)
    cycle();
  s.rst = 0;
  for (auto word : data)
    cycle(16, word);
  require(!s.status, "upload");
  cycle(0, 1);
  unsigned at, cmd;
  auto next = [&]() {
    return bool(events >> std::dec >> at >> std::hex >> cmd);
  };
  bool pending = next();
  unsigned pushes = 0, n = 0, mx = 0, run = 0, longest = 0, low = 8, stack = 0;
  unsigned period = argc == 7 ? std::stoul(argv[6]) : 0, row_max = 0;
  uint64_t warning = 0, transition = 0;
  unsigned warning_at = 0, transition_at = 0;
  uint64_t first = 0, last = 0;
  for (uint64_t i = 1; i < frames * 1200ULL + 100000; i++) {
    if (pending && at <= pushes && !(s.status & 2)) {
      if (cmd == 0x03000014) {
        warning = i;
        warning_at = at;
      }
      if (cmd >> 24 == 0x12 && !(cmd & 0xffff00)) {
        transition = i;
        transition_at = at;
      }
      if (trace)
        printf("WRITE %u %llu %08x\n", at, (unsigned long long)i, cmd);
      cycle(8, cmd);
      pending = next();
    } else
      cycle();
    if (s.pushed)
      pushes++;
    if (s.wr) {
      unsigned offset = s.addr - 0x80000000u;
      require(offset < 6144 || (offset >= 31768 && offset < 32768),
              "bank overwritten");
      if (offset >= 31768)
        stack = std::max(stack, 32768 - offset);
    }
    if (s.status & 8) {
      fprintf(stderr,
              "fault at frame %u (FIFO before pop %u, sample valid %u)\n", n,
              s.level, s.sample_valid);
      return 1;
    }
    if (!s.sample_valid)
      continue;
    if (!s.fast)
      low = std::min(low, unsigned(s.level));
    uint32_t word;
    require(bool(ref.read((char *)&word, 4)), "short reference");
    if (!s.fast && warning && n == warning_at + 1)
      printf("warning write to frame %u: %llu clocks\n", n,
             (unsigned long long)(i - warning));
    if (!s.fast && transition && n == transition_at)
      printf("jingle write to frame %u: %llu clocks\n", n,
             (unsigned long long)(i - transition));
    if (trace)
      printf("PCM %u %llu %u %08x\n", n, (unsigned long long)i,
             unsigned(s.level), unsigned(s.sample));
    if (word != s.sample) {
      fprintf(stderr, "frame %u expected %08x got %08x\n", n, word, s.sample);
      return 1;
    }
    if (n) {
      unsigned gap = i - last;
      if (period && n % period == 0)
        row_max = std::max(row_max, gap);
      mx = std::max(mx, gap);
      run = s.fast && gap > 562 ? run + 1 : 0;
      longest = std::max(longest, run);
      require(s.fast || gap == 562 || gap == 563, "bad PCM interval");
    } else
      first = i;
    last = i;
    if (++n == frames) {
      if (period && s.fast)
        printf("row_max=%u ", row_max);
      printf("PASS %s frames=%u mean=%.3f max=%u streak=%u low=%d "
             "deepest_write=%u B\n",
             s.fast ? "FAST" : "FIFO", n, double(last - first) / (n - 1), mx,
             longest, s.fast ? -1 : int(low), stack);
      return 0;
    }
  }
  return 1;
}

#include "Vsound.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>

int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  VerilatedContext ctx;
  ctx.commandArgs(argc, argv);
  Vsound s(&ctx);
  auto tick = [&](int addr = -1, unsigned data = 0) {
    s.host_we = addr >= 0;
    s.host_addr = addr & 31;
    s.host_wdata = data;
    s.clk = 0;
    s.eval();
    s.clk = 1;
    s.eval();
  };
  s.rst = 1;
  s.fast = 1;
  for (int i = 0; i < 10; ++i)
    tick();
  s.rst = 0;
  std::ifstream image(argv[1], std::ios::binary);
  if (!image)
    return 2;
  for (unsigned i = 0; i < 4096; ++i) {
    unsigned word = 0;
    image.read(reinterpret_cast<char *>(&word), 4);
    tick(16, word);
  }
  tick(0, 1);
  tick(8, std::strtoul(argv[2], nullptr, 0));
  unsigned n = 0;
  for (unsigned i = 0; i < 2000000 && n < 1024; ++i) {
    tick();
    n += s.sample_valid;
  }
  s.clk = 0;
  s.eval();
  s.final();
  return n == 1024 ? 0 : 1;
}

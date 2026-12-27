#include "Vdemo.h"
#include <cstdio>
#include <string>
int main(int argc, char **argv) {
  std::string dir = argc > 1 ? argv[1] : "build/hdmi";
  Vdemo dut;
  FILE *symbols = fopen((dir + "/tmds.raw").c_str(), "wb");
  FILE *audio = fopen((dir + "/pcm.txt").c_str(), "w");
  if (!symbols || !audio)
    return 1;
  dut.fast = 0;
  for (int t = -16; t < 11 * 858 * 525; t++) {
    dut.rst = t < 0;
    dut.clk = 0;
    dut.eval();
    dut.clk = 1;
    dut.eval();
    if (t < 0)
      continue;
    if (dut.status & 8) {
      fprintf(stderr, "SoundV fault at %d\n", t);
      return 1;
    }
    if (dut.sample_valid)
      fprintf(audio, "%d %d %08x\n", t, dut.command, dut.sample);
    fwrite(&dut.symbols, 4, 1, symbols);
  }
  fclose(symbols);
  fclose(audio);
}

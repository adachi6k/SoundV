#include "Vdemo.h"
#include <cstdint>
#include <cstdio>

int main(int argc, char **argv) {
  if (argc != 2)
    return 1;
  Vdemo dut;
  FILE *reference = fopen("music.raw", "rb");
  if (!reference)
    return 1;
  dut.rag_start = argv[1][0] == '1';
  if (dut.rag_start)
    fseek(reference, 200 * 6000 * 4, SEEK_SET);
  dut.fast = 0;
  int last = 0, count = 0;
  for (int t = -20; t < 8000000; ++t) {
    dut.rst = t < 0;
    dut.clk = 0;
    dut.eval();
    dut.clk = 1;
    dut.eval();
    if (t < 0)
      continue;
    if (dut.status & 8) {
      fprintf(stderr, "FIFO or bus fault at %d, sample %d\n", t, count);
      return 1;
    }
    if (dut.sample_valid) {
      uint32_t expected;
      if (fread(&expected, 4, 1, reference) != 1 || expected != dut.sample ||
          (count && t - last != 562 && t - last != 563)) {
        fprintf(stderr, "Mismatch %d at %d: %08x / %08x\n", count, t, expected,
                dut.sample);
        return 1;
      }
      last = t;
      ++count;
    }
  }
  fclose(reference);
  printf("%d matched samples\n", count);
  return count < 14000;
}

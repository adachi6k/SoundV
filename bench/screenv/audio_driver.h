#pragma once
#include "Vsound.h"
#include <string>

class AudioDriver {
  Vsound sound;

public:
  AudioDriver(VerilatedContext &ctx, const std::string &)
      : sound(&ctx, "audio") {
    sound.fast = 0;
  }
  unsigned status() const { return sound.status; }
  void tick(bool reset, bool write, unsigned addr, unsigned data) {
    sound.rst = reset;
    sound.host_we = write;
    sound.host_addr = addr;
    sound.host_wdata = data;
    sound.clk = 0;
    sound.eval();
    sound.clk = 1;
    sound.eval();
  }
  void finish() { sound.final(); }
};

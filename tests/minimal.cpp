#include "Vtop.h"
#include "player.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <fstream>

static Vtop dut;
static constexpr uint32_t base = 0x10000200;
static unsigned silent, played, uploads, starts, inject;
static bool sent;

static void require(bool ok, const char *msg) {
  if (!ok) {
    fprintf(stderr, "%s\n", msg);
    exit(1);
  }
}

static void tick(uint32_t addr = base + 4, bool write = false,
                 uint32_t data = 0) {
  dut.write_en = write;
  dut.addr = addr;
  dut.wdata = data;
  dut.clk = 0;
  dut.eval();
  dut.clk = 1;
  dut.eval();
  if (dut.valid) {
    if (!sent) {
      require(!dut.left && !dut.right, "unexpected sound before PLAY");
      ++silent;
    } else if (dut.left || dut.right) {
      if (!played) {
        printf("First PCM L=%d R=%d\n", (int16_t)dut.left, (int16_t)dut.right);
        require((int16_t)dut.left == -814 && (int16_t)dut.right == -730,
                "unexpected first stereo frame");
      }
      ++played;
    }
  }
}

static uint32_t status() {
  tick();
  return dut.rdata;
}

static void write_port(unsigned offset, uint32_t value) {
  if (offset == 0 && !value) {
    sent = false;
    silent = played = 0;
  }
  if (offset == 0 && value)
    ++starts;
  if (offset == 8) {
    require(value == SV_PLAY && !sent, "expected one PLAY 0");
    // Model host scheduling latency so several silent frames reach the pins.
    for (int i = 0; i < 2000; ++i)
      tick();
    require(silent >= 3, "missing valid silence");
    sent = true;
  }
  tick(base + offset, true, value);
  if (offset == 16 && ++uploads % 4096 == 0 && inject) {
    --inject;
    tick(base + offset, true, 0); // Inject a transfer fault before start.
  }
}

int main() {
  const sv_io io = {status, write_port};
  std::array<uint32_t, GAME_WORDS> game;
  std::ifstream f("build/game/game.bin", std::ios::binary);
  require(f.read(reinterpret_cast<char *>(game.data()), sizeof game) &&
              f.peek() == EOF,
          "game.bin size");
  dut.rst = 1;
  for (int i = 0; i < 8; ++i)
    tick();
  dut.rst = 0;
  tick(base + 32, true, 1);
  require(!status(), "address alias");
  game_log log{};
  for (unsigned attempt = 0; attempt < 4; ++attempt) {
    inject = attempt < 2 ? 0 : attempt - 1;
    uploads = starts = 0;
    auto result =
        play_game(&io, attempt == 1 ? nullptr : game.data(), game.data(), &log);
    require(uploads == (attempt == 1   ? 0
                        : attempt == 0 ? 4096
                                       : 8192),
            "unexpected upload count");
    require(log.count == (attempt < 2 ? 0 : attempt - 1), "retry count");
    for (unsigned j = 0; j < log.count; ++j) {
      auto r = log.failures[j];
      require(r.stage == SV_UPLOAD && r.words == 4096 && r.status == 8 &&
                  r.result == SV_FAULT,
              "lost failure report");
    }
    if (attempt == 3) {
      require(result == SV_FAULT && !starts && !status() && !dut.valid,
              "did not stop after second failure");
      break;
    }
    require(result == SV_OK && starts == 1, "failed to start");
    for (int i = 0; i < 16000; ++i)
      tick();
    require(played && status() == 5, "missing audio");
  }
  puts("PASS upload, warm restart, one retry and safe stop");
}

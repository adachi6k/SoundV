#!/bin/bash
set -eu
python3 - <<'PY'
import struct
from pathlib import Path
b = Path("build/game/game.bin").read_bytes()
Path("build/quest/run-out/audio.hex").write_text("".join("%08x\n"%v for v, in struct.iter_unpack("<I",b.ljust(16384,b"\0"))))
PY
cd build/quest
make -f ../../bench/quest/sim.mk BUILD=run-out quest-test

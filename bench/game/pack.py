"""Pack trusted code and validate the little-endian game audio data ABI."""
import struct
import sys
from pathlib import Path


def pack(engine, bank):
    if not 0 < len(engine) <= 4096 or len(bank) != 10048:
        raise ValueError("bad engine or bank size")
    for first, end, ticks, voice in struct.iter_unpack("<4H", bank[:16]):
        if not (first < end <= 1152 and ticks >= 512 and voice < 4):
            raise ValueError("bad track")
    for _, _, frames, wave in struct.iter_unpack("<4I", bank[16:64]):
        if not (0 < frames <= 65535 and wave < 4):
            raise ValueError("bad effect")
    if max(bank[3008:3136]) >= 96:
        raise ValueError("bad chord pitch")
    for a, b, c, chord, d, _ in struct.iter_unpack("6B", bank[3136:]):
        if chord & 127 >= 32 or any(96 <= n < 255 for n in (a, b, c, d)):
            raise ValueError("bad event")
    return engine.ljust(4096, bytes(1)) + bank


if __name__ == "__main__":
    code, data, output = map(Path, sys.argv[1:])
    output.write_bytes(pack(code.read_bytes(), data.read_bytes()))

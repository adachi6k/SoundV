"""D2 raw bank layout and deterministic non-musical test input."""
from pathlib import Path
import struct
import sys


def fixture():
    pitch = struct.pack("<96I", *(x * 1234567 for x in range(96)))
    sine = bytes(range(256))
    # Opposite signs, detune, all drums, then hold and release.
    rows = bytes([1, 3, 7, 11, 13, 17, 15, 0, 255, 31, 255, 0, 255, 15]) * 256
    waves = b"".join(struct.pack("<hh", i * 79, -i * 67 - 1)
                     for i in range(-64, 64)) * 6
    drums = bytes((x * 157) & 255 for x in range(18328))
    return pitch + sine + rows + waves + drums


def validate(bank):
    if len(bank) != 25624:
        raise ValueError("D2 needs 25624 bytes")
    for offset in range(640, 4224, 7):
        if any(95 < n < 255 for n in bank[offset:offset+6]) or bank[offset+6] > 15:
            raise ValueError(f"invalid row {(offset - 640) // 7}")
    # Bound each channel before PADD.H, including both detuned copies.
    for lane in (0, 1):
        peaks = [max(map(abs, struct.unpack_from("<256h", bank, 4224 + 512*i)[lane::2]))
                 for i in range(6)]
        total = (sum(peaks) * 32000 + peaks[0] * 8000 + peaks[2] * 16000)
        if total // 65536 + 8 > 32767:
            raise ValueError("insufficient packed mix headroom")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        Path(sys.argv[1]).write_bytes(fixture())
    else:
        path, code, out = map(Path, sys.argv[1:])
        bank = path.read_bytes()
        validate(bank)
        engine = code.read_bytes()
        if not 0 < len(engine) <= 6144:
            raise ValueError("invalid engine size")
        out.write_bytes((engine.ljust(6144, b"\0") + bank).ljust(32768, b"\0"))

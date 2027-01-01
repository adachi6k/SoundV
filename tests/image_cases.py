"""Generate reproducible host fixtures, including valid-CRC mismatches."""
from pathlib import Path
import struct
import zlib

root = Path("build/images")
for profile in ("game16", "game32", "d2"):
    data = (root / f"{profile}.svi").read_bytes()
    out = root / profile
    out.mkdir(exist_ok=True)
    (out / "short.svi").write_bytes(data[:-1])
    (out / "long.svi").write_bytes(data + b"\0")
    for name, pos in (("magic", 0), ("generation", 4), ("capacity", 8),
                      ("isa", 12), ("entry", 16), ("offset", 20),
                      ("length", 24), ("words", 28), ("crc", 32),
                      ("header", 36), ("corrupt", 40), ("tail", -1)):
        bad = bytearray(data)
        bad[pos] ^= 0x40
        if pos == -1:
            struct.pack_into("<I", bad, 32, zlib.crc32(bad[40:]))
        if pos < 36:
            struct.pack_into("<I", bad, 36, zlib.crc32(bad[:36]))
        (out / f"{name}.svi").write_bytes(bad)

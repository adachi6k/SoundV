"""Wrap trusted SoundV build outputs. See docs/image.md."""
import argparse
from pathlib import Path
import struct
import zlib

# generation, bytes, ISA, bank offset, bank length, input file length
PROFILES = {
    "game16": (1, 16384, 3, 4096, 10048, 14144),
    "game32": (1, 32768, 3, 4096, 10048, 14144),
    "d2": (2, 32768, 63, 6144, 25624, 32768),
}


def package(profile, raw):
    generation, size, isa, offset, length, expected = PROFILES[profile]
    if len(raw) != expected or any(raw[offset + length:]):
        raise ValueError("unexpected firmware length or nonzero stack region")
    payload = raw.ljust(size, b"\0")
    header = struct.pack("<4s8I", b"SVI1", generation, size, isa, 0x80000000,
                         offset, length, size // 4, zlib.crc32(payload))
    return header + struct.pack("<I", zlib.crc32(header)) + payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes(package(args.profile, args.source.read_bytes()))

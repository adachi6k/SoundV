"""Negative checks plus a high-level stereo mix that clips on both sides."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench/d2"))
from bank import fixture, validate

data = bytearray(fixture())
validate(data)
for offset, value in [(640, 96), (646, 16)]:
    bad = data.copy()
    bad[offset] = value
    try:
        validate(bad)
    except ValueError:
        continue
    raise AssertionError("bad row accepted")

data[4224:7296] = struct.pack("<hh", -32768, 32767) * 768
try:
    validate(data)
except ValueError:
    pass
else:
    raise AssertionError("packed sum may overflow")

# Keep the packed sum in range, then saturate the final wide mix with drums.
data[4224:7296] = struct.pack("<hh", -8501, 8501) * 768
data[7296:] = bytes([128, 127]) * 9164
validate(data)
Path(sys.argv[1]).write_bytes(data)

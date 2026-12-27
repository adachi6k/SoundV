from pathlib import Path
import struct

for name in ("pcm", "combo"):
    image = Path(f"build/screen/{name}.bin").read_bytes()
    assert 0 < len(image) <= 16384
    print(f"static const uint32_t {name}_image[] = {{")
    for word, in struct.iter_unpack("<I", image + bytes(-len(image) % 4)):
        print(f"0x{word:08x},")
    print("};")

from pathlib import Path
from font import label, pixels
import struct
import sys

out = Path(sys.argv[1])
fw = Path("build/screen/combo.bin").read_bytes()
assert len(fw) <= 2048
words = struct.unpack("<512I", fw.ljust(2048, b"\0"))
(out / "fw.hex").write_text("".join(f"{w:08x}\n" for w in words))


label(0, 2, "SOUNDV", 3)
label(122, 2, "HDMI 48KHZ", 2)
for i, name in enumerate(["PCM   8 VOICES", "PSG   3 + NOISE",
                          "FM    2 VOICES", "ADPCM 4 BIT",
                          "MIX   PCM PSG FM"]):
    label(12, 19 + i * 10, f"0{i+1}  " + name, 2)
label(0, 72, "L", 2)
label(0, 82, "R", 2)
(out / "panel.bin").write_text("\n".join(pixels) + "\n")

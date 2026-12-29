"""Assemble the tested standalone core. Invoked inside a fresh git archive."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def version(*args):
    return subprocess.check_output(args, text=True).splitlines()[0]


lm = Path(os.environ["LM"])
manifest = {
    "soundv": sys.argv[1],
    "lm_url": os.environ["LM_URL"],
    "lm_tag": os.environ["LM_TAG"],
    "lm_commit": os.environ["LM_COMMIT"],
    "lm_filelist": "target/small/rtl.f",
    "clock_khz": 27000,
    "tools": {
        "frontend": version(os.getenv("SLANG_YOSYS", str(Path.home() / "oss-cad-suite/bin/yosys")), "-V"),
        "yosys": version("yosys", "-V"),
        "verilator": version("verilator", "--version"),
        "cross_compiler": version(os.getenv("CROSS", "riscv64-unknown-elf-") + "gcc", "--version"),
        "host_compiler": version(os.getenv("CC", "cc"), "--version"),
        "python": sys.version.split()[0],
    },
    "build": "make game rtl-export CLOCK_KHZ=27000",
    "reproduce": "make lm && make package",
    "transformation": "Unmodified LM Small and SoundV RTL elaborated by slang, "
                      "flattened and lowered to Verilog by Yosys via rtl/export.sh.",
}
sources = {
    "README.md": "docs/standalone.md",
    "LICENSE": "LICENSE",
    "LICENSE.goma-lm": lm / "LICENSE",
    "soundv.v": "build/rtl/soundv.v",
    "game.bin": "build/game/game.bin",
    "game_audio.h": "src/game_audio.h",
    "soundv_host.h": "src/soundv_host.h",
    "player.c": "examples/minimal/player.c",
    "player.h": "examples/minimal/player.h",
    "top.sv": "examples/minimal/top.sv",
    "minimal.cpp": "tests/minimal.cpp",
    "Makefile": "examples/minimal/standalone.mk",
}
files = {name: Path(source).read_bytes() for name, source in sources.items()}
files["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
files["SHA256SUMS"] = "".join(
    f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
).encode()
with ZipFile("soundv.zip", "w") as archive:
    for name, data in sorted(files.items()):
        entry = ZipInfo(name)
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, data, compress_type=ZIP_DEFLATED)

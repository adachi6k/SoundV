"""Build and re-read a local integration archive after the five routes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from report import check, check_timing, summarize

FILES = (
    "LICENSE", "THIRD_PARTY.md", "rtl/lm.env", "rtl/README.md",
    "src/soundv.h", "src/soundv_host.h", "src/game_audio.h", "src/d2_host.h", "src/d2_commands.h",
    "docs/image.md", "docs/d2-commands.md", "docs/d2-multi.md",
    "docs/standard.md", "docs/migration.md", "docs/standard-demo.md",
    "bench/gowin/README.md",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args]).decode().strip()


def check_inputs():
    changes = git("status", "--porcelain", "--untracked-files=all", "--",
                  *FILES, "bench", "src", "Makefile", "rtl")
    if changes:
        sys.exit("Commit the inputs before recording release measurements.\n" + changes)


def verify(path, entries):
    with zipfile.ZipFile(path) as bundle:
        check(sorted(bundle.namelist()) == sorted(entries), "unexpected archive entries")
        with tempfile.TemporaryDirectory(dir=path.parent) as directory:
            bundle.extractall(directory)
            for name, data in entries.items():
                check((Path(directory) / name).read_bytes() == data, name)
            subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=directory, check=True)
            subprocess.run(["verilator", "--lint-only", "--top", "soundv", "soundv.sv"],
                           cwd=directory, check=True)
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-Isrc", "-fsyntax-only", "-xc", "-"], cwd=directory,
                           input='#include "soundv.h"\n_Static_assert(SV_RAM_WORDS == 8192, "standard");\n',
                           text=True, check=True)
            subprocess.run([sys.executable, "-B", "bench/image.py", "d2scene",
                            str(Path(directory) / "soundv.elf"), str(Path(directory) / "verified.bin"),
                            "--cpu", "small-dsp", "--compare", str(Path(directory) / "soundv.bin")],
                           check=True)
            for kib in (16, 32):
                source = ('#include "game_audio.h"\n#include "d2_host.h"\n'
                          f'_Static_assert(SV_RAM_WORDS == {kib * 256}, "capacity");\n')
                subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                                f"-DSV_RAM_KIB={kib}", "-Isrc", "-fsyntax-only", "-xc", "-"],
                               cwd=directory, input=source, text=True, check=True)


def main(root):
    reports = summarize(root)
    check_timing(reports)
    check(json.loads((root / "summary.json").read_text()) == reports, "stale summary")
    rev = git("rev-parse", "HEAD")
    check((root / "COMMIT").read_text().strip() == rev, "stale checkout")
    check_inputs()
    entries = {name: Path(name).read_bytes() for name in FILES}
    rtl = Path("build/release/soundv.sv").read_bytes()
    lm = Path(os.environ.get("LM") or "build/goma-lm")
    pin = git("-C", str(lm), "rev-parse", "HEAD")
    check(("LM_COMMIT=" + pin) in entries["rtl/lm.env"].decode(), "LM checkout")
    check(pin.encode() in rtl.splitlines()[0], "LM package")
    check((lm / "LICENSE").read_bytes() == entries["LICENSE"], "review LM license")
    check(rtl.endswith(b"".join(b"// " + line for line in
                                entries["LICENSE"].splitlines(keepends=True))),
          "missing embedded license")
    check(b"Morty expanded SYNTHESIS sources" in rtl, "missing transformation notice")
    entries["soundv.sv"] = rtl
    for name in ("soundv.bin", "soundv.elf"):
        entries[name] = (Path("build/standard") / name).read_bytes()
    entries["COMMIT"] = (rev + "\n").encode()
    entries["BASELINE"] = (root / "BASELINE").read_bytes()
    entries["summary.json"] = (root / "summary.json").read_bytes()
    entries["SHA256SUMS"] = "".join(f"{digest(data)}  {name}\n"
                                    for name, data in sorted(entries.items())).encode()
    output = root / f"soundv-{rev[:12]}.zip"
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, data in entries.items():
            bundle.writestr(name, data)
    verify(output, entries)
    print(f"Checked {output}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--preflight"]:
        check_inputs()
    else:
        main(Path(sys.argv[1]))

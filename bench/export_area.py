"""Compare a SoundV elaboration with its Verilog export, before and after mapping."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


def run(directory, script, log):
    with (directory / log).open("w") as out:
        subprocess.run(["yosys", "-p", script], cwd=directory, stdout=out, check=True)


def cells(directory, name):
    design = json.loads((directory / f"{name}.json").read_text())
    return design["modules"]["soundv"]["cells"]


def memories(directory, name, reader):
    # Use the same passes on both inputs. Keep this separate from synth_gowin
    # so the inspection cannot change the inputs to technology mapping.
    run(
        directory,
        f"{reader}; proc; opt; memory_collect; write_json {name}-mem.json",
        f"{name}-mem.log",
    )
    banks = {}
    for key, cell in cells(directory, name + "-mem").items():
        if cell["type"] == "$mem_v2":
            params = cell["parameters"]
            banks[key] = tuple(
                int(params[p], 2) for p in ("SIZE", "WIDTH", "RD_PORTS", "WR_PORTS")
            )
    return banks


def synthesize(directory, name, reader):
    run(
        directory,
        f"{reader}; synth_gowin -top soundv -json {name}.json; stat",
        f"{name}.log",
    )
    counts = Counter(cell["type"] for cell in cells(directory, name).values())
    lut = sum(counts[f"LUT{i}"] for i in range(1, 5))
    ff = sum(n for cell, n in counts.items() if cell.startswith("DFF"))
    print(name, lut, ff, *(counts[k] for k in ("ALU", "MULT18X18", "RAM16SDP4", "SP")))
    return counts


def main(directory, clock, archive):
    verilog = "soundv.v"
    if archive:
        with ZipFile(archive) as kit:
            manifest = json.loads(kit.read("manifest.json"))
            if manifest["clock_khz"] != int(clock):
                sys.exit("Set CLOCK_KHZ to match the ZIP manifest")
            print("ZIP commits:", manifest["soundv"], manifest["lm_commit"])
            verilog = "kit.v"
            (directory / verilog).write_bytes(kit.read("soundv.v"))

    source = "read_rtlil soundv.il"
    export = f"read_verilog {verilog}"
    before = memories(directory, "source", source)
    after = memories(directory, "export", export)
    print("Memory (depth, width, read ports, write ports): source -> export")
    for key in sorted(before.keys() | after.keys()):
        print(key, before.get(key), "->", after.get(key, "expanded"))

    print("Input LUT1-4 FF ALU MULT18X18 RAM16SDP4 SP", flush=True)
    original = synthesize(directory, "source", source)
    mapped = synthesize(directory, "export", export)
    # Only the one-word array in the decode skid buffer is intentionally lowered.
    if any(after.get(k) != v for k, v in before.items() if v[0] > 1):
        sys.exit("A multi-word memory changed during export")
    if not original["RAM16SDP4"] or mapped["RAM16SDP4"] < original["RAM16SDP4"]:
        sys.exit("Check distributed RAM inference in the GW1N synthesis logs")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])

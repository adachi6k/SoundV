"""Summarize mapped primitives, expanding preserved units per instance."""
import json
import sys
from collections import Counter
from pathlib import Path


def report(label, counts):
    lut = sum(counts[f"LUT{i}"] for i in range(1, 5))
    ff = sum(n for cell, n in counts.items() if cell.startswith("DFF"))
    print(f"{label:20} {lut:6} {ff:5} {counts['ALU']:5} "
          f"{counts['MULT18X18']:5} {counts['RAM16SDP4']:5}")


def read_netlist(path, top):
    modules = json.loads(Path(path).read_text())["modules"]
    units = {}

    def visit(module):
        count = Counter()
        for cell in modules[module]["cells"].values():
            kind = cell["type"]
            if kind in modules and "blackbox" not in modules[kind]["attributes"]:
                child = visit(kind)
                if module == top:
                    units.setdefault(kind.split("$")[0], Counter()).update(child)
                count.update(child)
            else:
                count[kind] += 1
        return count

    total = visit(top)
    return total, units


print("configuration           LUT    FF   ALU   DSP   RAM")
if "pcm" in sys.argv:
    for dual in (0, 1):
        cells, _ = read_netlist(f"build/pcm{dual}.json", "pcm")
        report(f"PCM {dual + 1} DSP", cells)
        if cells["MULT18X18"] != dual + 1:
            raise RuntimeError("unexpected DSP count")
else:
    variants = ("obi", "raw", "direct", "zmmul", "hier")
    if "embedded" in sys.argv:
        variants = ("small4", "small4e")
    if "compact" in sys.argv:
        variants = ("zmmul", "wb", "fetch", "fetch4", "minimalcsr", "small", "dual4", "small4")
    for variant in variants:
        base = Path("build") / ("" if variant == "obi" else variant)
        cells, units = read_netlist(base / "core.json", "core")
        report(variant, cells)
        if variant == "hier":
            if not {"csr", "dvu", "rf_2r2w", "ifu", "mlu"} <= units.keys():
                raise RuntimeError("missing units in hierarchy")
            for name, part in sorted(units.items()):
                report("  " + name, part)
                cells.subtract(part)
            report("  remaining logic", cells)

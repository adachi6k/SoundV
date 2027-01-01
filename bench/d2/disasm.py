"""Annotate Zilx draft 0.9 words even with older binutils."""
import re
import sys

counts = {"lxsb": 0, "lxsw": 0}
for line in sys.stdin:
    match = re.match(r"(\s*[0-9a-f]+:\s+)([0-9a-f]{8})\s+", line)
    if match:
        word = int(match[2], 16)
        # Draft instructions may be printed as .4byte or .insn.
        opcode = word & 0x7f
        fields = ()
        if opcode in (0x2f, 0x33, 0x3b):
            fields = (7, 15, 20)
        elif opcode == 0x1b:
            fields = (7, 15)
        fixed = any(((word >> shift) & 31) in (3, 4) for shift in fields)
        if sys.argv[1] != "trap" and (
                fixed or re.search(r"\bx[34]\b", line.split("#")[0])):
            sys.exit("unexpected gp/tp use: " + line)
        if word & 0xfe00007f == 0xd000002f:
            op = {0: "lxsb", 2: "lxsw"}[(word >> 12) & 7]
            counts[op] += 1
            rd, index, base = [(word >> shift) & 31 for shift in (7, 15, 20)]
            line = f"{match[0]}{op}\tx{rd}, (x{base}), x{index}\n"
        elif word & 0xfe00707f in (0x8000703b, 0x8000003b):
            op = "pmulh.h" if word & 0x7000 else "padd.h"
            rd, a, b = [(word >> shift) & 31 for shift in (7, 15, 20)]
            line = f"{match[0]}{op}\tx{rd}, x{a}, x{b}\n"
    print(line, end="")
print(counts, file=sys.stderr)
if any(bool(n) != (sys.argv[1] != "plain") for n in counts.values()):
    sys.exit("unexpected Zilx selection")

"""Check dependent RV32 register writes against an independent Python model."""
import pathlib
import random
import subprocess
import sys
import tempfile

cross, simulator = sys.argv[1:3]
embedded = sys.argv[3:] == ["rv32e"]
limit = 15 if embedded else 31
arch = "rv32e_zmmul" if embedded else "rv32i_zmmul"
abi = "ilp32e" if embedded else "ilp32"
rng = random.Random(20261227)
base = 0x80003800
regs = [0] * limit + [base]
data = [rng.getrandbits(32) for _ in range(16)]
code = ['.section .init,"ax"', ".global _start", "_start:", f"li x{limit},{base}"]
expected = []
for i, value in enumerate(data):
    code += [f"li x1,{value}", f"sw x1,{4*i}(x{limit})"]
for rd in range(1, limit):
    regs[rd] = data[rd % 16]
    code.append(f"lw x{rd},{4*(rd % 16)}(x{limit})")

# The last register stays the RAM base. Bias dependencies towards the last result and
# include repeated destinations as well as independent and dependent reads.
last = 0
for block in range(16):
    for i in range(128):
        rd = last if i % 12 == 1 else rng.randrange(limit)
        a = last if i % 12 in (5, 9) else rng.randrange(limit)
        b = rng.randrange(limit)
        op = rng.choice(("add", "sub", "xor", "mul", "mulhu", "lw"))
        if i % 4 == 0 or op == "lw":
            slot = rng.randrange(16)
            value = data[slot]
            code.append(f"lw x{rd},{4*slot}(x{limit})")
        else:
            x, y = regs[a], regs[b]
            value = {"add": x + y, "sub": x - y, "xor": x ^ y,
                     "mul": x * y, "mulhu": (x * y) >> 32}[op]
            code.append(f"{op} x{rd},x{a},x{b}")
        if rd:
            regs[rd] = value & 0xffffffff
        last = rd
    for reg, value in enumerate(regs):
        offset = 128 + 4 * reg
        code.append(f"sw x{reg},{offset}(x{limit})")
        expected.append(f"store {base+offset:08x} {value:08x}")

code += ["li x1,0x10000000", "li x2,1", "sw x2,0(x1)", "j ."]
with tempfile.TemporaryDirectory(dir="build") as tmp:
    path = pathlib.Path(tmp)
    elf, image = path / "test.elf", path / "test.hex"
    subprocess.run([cross + "gcc", f"-march={arch}", f"-mabi={abi}",
                    "-mno-relax", "-nostdlib", "-T", "bench/link.ld",
                    "-x", "assembler", "-", "-o", elf],
                   input="\n".join(code) + "\n", text=True, check=True)
    subprocess.run([cross + "objcopy", "-O", "binary", elf, path / "test.bin"],
                   check=True)
    blob = (path / "test.bin").read_bytes()
    if len(blob) > base - 0x80000000:
        raise ValueError("program overlaps data")
    image.write_text("".join(f"{blob[i:i+4][::-1].hex()}\n"
                             for i in range(0, len(blob), 4)))
    trace = subprocess.check_output([simulator, f"+hex={image}"], text=True)

if "result 00000001" not in trace.splitlines():
    raise RuntimeError("test did not complete")
actual = [line for line in trace.splitlines() if line.startswith("store 800038")][16:]
for i, (got, want) in enumerate(zip(actual, expected, strict=True)):
    if got != want:
        raise RuntimeError(f"block {i//len(regs)}, x{i%len(regs)}: {got} expected {want}")
print(f"{simulator}: {len(expected)} register checks passed")

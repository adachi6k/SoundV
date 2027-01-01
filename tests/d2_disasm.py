"""Exercise draft words printed as data by older objdump versions."""
import subprocess
import sys


def check(word, forbidden):
    result = subprocess.run(
        [sys.executable, "bench/d2/disasm.py", "indexed"],
        input="0: d09282af .4byte\n4: d125252f .4byte\n"
              f"8: {word:08x} .4byte 0x{word:08x}\n",
        text=True, capture_output=True)
    if forbidden:
        assert result.returncode and "gp/tp" in result.stderr, result
    else:
        assert not result.returncode, result


for opcode in (0xd000002f, 0x8000703b, 0x08004033, 0x0e005033, 0x8100401b):
    for reg in (3, 4):
        for shift in (7, 15, 20):
            # In an immediate shift these five bits are not a register.
            check(opcode | (reg << shift), opcode != 0x8100401b or shift != 20)
check(0xd032852f, True)
print("PASS raw register checks")

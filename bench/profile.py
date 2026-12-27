"""Count entry-to-entry cycles and instructions retired inside mix_frame."""
import collections
import pathlib
import re
import subprocess
import sys

cross = sys.argv[1]
simulator = sys.argv[2] if len(sys.argv) > 2 else "build/obj/Vtb"


def capture(*args):
    return subprocess.check_output(args, text=True).strip()


def check_stores(symbols, trace, entry, n, stack):
    """Check every phase update and frame against the shared C vectors."""
    def address(name):
        return int(re.search(rf"^(\w+) \w+ b {name}$", symbols, re.M)[1], 16)

    voices, output = address("voices"), address("output")
    start = re.search(rf"^\d+ {entry:08x}$", trace, re.M).start()
    writes = [(int(a, 16), int(v, 16)) for a, v in re.findall(
        r"^store (\w+) (\w+)$", trace[start:], re.M
    ) if int(a, 16) != 0x10000000]
    # ILP32E may spill the caller's output pointer across mix_frame.
    # Exclude only the stack range reported by GCC, and count these writes.
    payload = [(a, v) for a, v in writes if not 0x80004000 - stack <= a < 0x80004000]
    golden = iter(capture("build/vectors", str(n), "0").split("@1000")[1].split())
    expected = []
    for frame in range(128):
        sample = int(next(golden), 16)
        for i in range(n):
            expected.append((voices + 20 * i + 4, int(next(golden), 16)))
        expected.append((output + 4 * frame, sample))
    if payload != expected:
        raise RuntimeError(f"{n}ch phase or frame store mismatch")
    return len(writes) - len(payload)


print("ch mean min max text mixer data bss static_stack hash dual_writes_total stack_writes_after_entry")
for n in (4, 8, 16, 32):
    directory = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else "build")
    base = str(directory / str(n))
    elf = base + ".elf"
    symbols = capture(cross + "nm", "-S", elf)
    entry, length = map(
        lambda x: int(x, 16),
        re.search(r"(\w+) (\w+) T mix_frame", symbols).groups(),
    )
    instructions = {
        int(pc, 16): op
        for pc, op in re.findall(
            r"^\s*([\da-f]+):\s+[\da-f]+\s+(\w+)",
            capture(cross + "objdump", "-d", "-M", "no-aliases", elf),
            re.M,
        )
    }
    trace = capture(simulator, "+hex=" + base + ".hex")
    checksum = capture(f"build/{n}.host")
    if "result " + checksum not in trace.splitlines():
        raise RuntimeError(f"{n}ch output mismatch")
    counts = collections.Counter()
    times = []
    for t, addr in re.findall(r"^(\d+) ([\da-f]{8})$", trace, re.M):
        pc = int(addr, 16)
        if pc == entry:
            times.append(int(t))
        if entry <= pc < entry + length:
            counts[instructions[pc]] += 1
    if len(times) != 128 or counts["mul"] != 256 * n:
        raise RuntimeError(f"unexpected profile {times[:3]} {counts}")
    cycles = [b - a for a, b in zip(times, times[1:])]
    sizes = capture(cross + "size", elf).splitlines()[1].split()[:3]
    stack = sum(
        int(line.split()[1])
        for path in directory.glob(f"{n}.elf-*.su")
        for line in path.read_text().splitlines()
    )
    stack_writes = check_stores(symbols, trace, entry, n, stack)
    print(n, round(sum(cycles) / len(cycles), 2), min(cycles), max(cycles),
          sizes[0], length, *sizes[1:], stack, checksum,
          trace.count("dual ") if len(sys.argv) > 2 else "-", stack_writes)
    print(sum(counts.values()), dict(counts))

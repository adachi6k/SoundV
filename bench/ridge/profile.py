"""Benchmark isolated score rows in the fast-draining small4 Verilator harness."""
from pathlib import Path
import os
import struct
import subprocess

out = Path("build/ridge")
image = (out/"ridge.bin").read_bytes()
nm = subprocess.check_output([os.getenv("CROSS", "riscv64-unknown-elf-")+"nm",
                              out/"ridge.elf"], text=True)
offset = next(int(line.split()[0],16)-0x80000000 for line in nm.splitlines()
              if line.endswith(' b row'))
assert len(image) <= offset < 16384
for index in (0, 64, 384, 640, 768, 896, 906, 1023):
    test = image.ljust(offset, b'\0')+struct.pack('<I', index)
    path = out/'profile.bin'
    path.write_bytes(test)
    trace = subprocess.check_output(['build/screen/sound-obj/Vsound',path,'0'],text=True)
    pushes = [line.split() for line in trace.splitlines() if ' push ' in line]
    times = [int(line[1]) for line in pushes]
    samples = b''.join(struct.pack('<I',int(line[3],16)) for line in pushes)
    expected = subprocess.check_output([out/'render',str(index),'1024'])
    assert len(samples)==4096 and samples==expected[:4096]
    intervals = [b-a for a,b in zip(times,times[1:])]
    mean = sum(intervals)/len(intervals)
    print(f'row {index:4}  mean {mean:6.2f}  max {max(intervals)}  load {mean*100/562.5:5.1f}%')
    assert mean < 562.5

"""Compare two complete wraps, independently expanded orders and RTL output."""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, "bench")
from multi import DEFAULT, pack, validate_multi

root = Path("build/d2")
raw = Path(sys.argv[1]).read_bytes()
single = pack(raw, DEFAULT)


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("invalid score accepted")


base = DEFAULT[0]
for field, values in dict(id=[-1, 8, True], period=[255, 65536],
                          loop=[-1, 64], order=[[], [64], [-1], [True]]).items():
    for v in values:
        rejects(pack, raw, [base, dict(dict(base, id=1), **{field: v})])
rejects(pack, raw, [base, base])
rejects(pack, raw, [dict(base, id=1)])
rejects(pack, raw, [dict(base, id=i) for i in range(5)])
for offset, value in [(640, 59), (643, 2), (645, 0), (646, 1),
                      (648, 0), (650, 64), (708, 58), (964, 96), (970, 16)]:
    bad = bytearray(single)
    bad[offset] = value
    rejects(validate_multi, bad)

# Give each source block a distinct first note even on the repetitive fixture.
distinct = bytearray(raw)
for p in range(64):
    distinct[640 + p*56] = p + 1
distinct = bytes(distinct)
rejects(pack, distinct, DEFAULT)
validate_multi(pack(distinct, [dict(base, order=list(range(58)))]))


def render(bank, frames, events, multi=True):
    path = root / "multi-events.txt"
    path.write_text(events)
    return subprocess.check_output([root / ("render-multi" if multi else "render"),
                                    str(frames), path], input=bank)


play = "0 01000000\n"
frames = 4022 * 512 * 2 + 1
assert render(single, frames, play) == render(raw, frames, play, False)
print("PASS two legacy wraps including the first frame of lap three", flush=True)

# Compare a nonzero loop with hand-expanded legacy blocks, independent of next_row.
other = dict(id=7, period=4022, order=[1, 0], loop=1)
pair = pack(distinct, [dict(base, order=[0, 1]), other])
expanded = distinct[:640] + distinct[696:752] + distinct[640:696]*63 + distinct[4224:]
assert render(pair, 4022*25, "0 10000007\n") == render(expanded, 4022*25, play, False)
print("PASS shared patterns and nonzero loop", flush=True)


def probe(image, pcm, period=0):
    path = root / "multi-ref.raw"
    path.write_bytes(pcm)
    for fast in ("1", "0"):
        subprocess.run([root / "obj/Vprobe", image, path, root / "multi-events.txt",
                        str(len(pcm)//4), fast, str(period)], check=True)


def image(bank):
    path = root / "multi-test.bin"
    path.write_bytes((root / "multi.bin").read_bytes()[:6144] + bank + bytes(1000))
    return path


stress = Path("bench/d2/stress.txt").read_text()
pcm = render(raw, 4022*9 + 1, stress, False)
for label, path in [("single", root / "audio.bin"), ("shared", image(single))]:
    print(label, flush=True)
    probe(path, pcm, 4022)

fast = pack(distinct, [dict(base, order=[0, 1], period=65535),
                       dict(other, period=256)])
# The fast song must leave its first row after exactly 256 frames.
slow = pack(distinct, [dict(base, order=[0, 1]), other])
start = "0 10000007\n"
short_pcm = render(fast, 512, start)
slow_pcm = render(slow, 512, start)
assert short_pcm[:256*4] == slow_pcm[:256*4]
assert short_pcm[256*4:] != slow_pcm[256*4:]
events = ("0 10000007\n7000 02000000\n7100 10000006\n7200 05000000\n"
          "7500 10000100\n8000 10000000\n8100 02000000\n8200 05000000\n"
          "8700 07000000\n8800 05000000\n9200 10000007\n9500 01000000\n")
pcm = render(fast, 12000, events)
assert pcm == render(fast, 12000, events.replace("7100 10000006\n", "")
                     .replace("7500 10000100\n", ""))
assert not any(pcm[8700*4:9200*4])
probe(image(fast), render(fast, 12000, events))
print("PASS two fast loops, song changes, pause, resume, stop and invalid IDs")

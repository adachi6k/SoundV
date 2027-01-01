"""Use drum sentinels as independent clocks for the scene engine."""
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, "bench")
from multi import pack

host_only = sys.argv[1:] == ["--host-only"]
root = Path("build/d2")
raw = bytearray((root / "fixture.bank").read_bytes())
# Kick cursor is audible, so a restart is distinguishable from a return.
raw[7296:11192] = bytes(2 + i % 11 for i in range(3896))
raw[11192:15592] = bytes([30])*4400
raw[15592:17208] = bytes([50])*1616
for i in range(24):
    raw[640+i*7:647+i*7] = bytes(6) + bytes([1 << (i//8)])
songs = [dict(id=i, order=[i], period=256, loop=0) for i in range(3)]
bank = pack(bytes(raw), songs)
events = root / "scene-events.txt"


def render(plan, count=6000, source=bank):
    events.write_text("".join(f"{n} {cmd:08x}\n" for n, cmd in sorted(plan.items())))
    pcm = subprocess.check_output([root / "render-scene", str(count), events], input=source)
    return struct.unpack(f"<{count}I", pcm)


play, pause, resume, stop = 0x01000000, 0x02000000, 0x05000000, 0x07000000
scene, jingle, layers = 0x11000000, 0x12000000, 0x13000000
beat, bar = 0x100, 0x200
a = render({0: play})
b = render({0: scene + 1})
c = render({0: jingle + 2})
assert len({a[0], b[0], c[0], 0}) == 4
assert not any(c[2048:])
for when, due in [(beat, 1024), (bar, 4096)]:
    actual = render({0: play, 7: scene + bar + 2, 8: scene + when + 1,
                     9: scene + 7, 60: pause, 160: resume})
    assert actual == a[:60] + (0,)*100 + a[60:due] + b[:5900-due]
    assert render({0: play, due: scene + when + 1}) == a[:due] + b[:6000-due]

p = render({0: play, 91: jingle + 2, 140: pause, 240: resume})
assert p == a[:91] + c[:49] + (0,)*100 + c[49:2048] + a[91:3852]
assert render({0: play, 91: jingle + 2, 151: jingle + 2})[2199:] == a[91:3892]
assert render({0: play, 40: jingle + 2, 130: play})[130:] == a[:5870]
assert render({0: play, 40: scene + beat + 1, 130: play})[130:] == a[:5870]
assert not any(render({0: play, 43: jingle + 2, 81: stop, 93: resume})[81:])
assert not any(render({0: play, 30: layers + beat})[1024:])
assert render({0: play, 30: layers, 90: layers + 255})[256:] == a[256:]
fade = render({0: play, 100: 0x06000100, 110: pause, 210: resume})
assert fade[246] and not any(fade[247:])
assert render({0: play, 100: 0x06000100, 111: 0x040000ff})[111:] == a[111:]
# A scheduled change freezes during pause. A replacement ramp starts
# at the actual current gain, including when issued at a row boundary.
assert render({0: scene + beat + 1}) == b
assert render({0: play, 60: pause, 61: scene + beat + 1, 160: resume}) == (
    a[:60] + (0,)*100 + a[60:1024] + b[:4876])
assert render({0: play, 60: jingle + 2, 70: stop, 80: play})[80:] == a[:5920]
# Halfway through a 48-frame fade to zero the current volume is 128.
for at in (50, 256):
    ramp = render({0: play, at-24: 0x06000100, at: 0x060001ff})
    baseline = render({0: play, at-1: 0x04000080, at: 0x060001ff})
    assert ramp[at:at+48] == baseline[at:at+48]
    assert ramp[at+47:] == a[at+47:]
assert not any(render({0: play, 20: 0x04000000})[20:])
print("PASS beat, bar, pause, retry, jingle return, layers and fade", flush=True)


def check_return(source, plan, start, expected):
    count = start + len(expected)
    actual = render(plan, count, source)
    assert actual[start:] == expected, plan
    if host_only:
        return
    ref = root / "return.raw"
    ref.write_bytes(struct.pack(f"<{count}I", *actual))
    image = root / "return.bin"
    image.write_bytes((root / "scene.bin").read_bytes()[:6144] + source + bytes(1000))
    subprocess.run([root / "obj/Vprobe", image, ref, events, str(count), "0"], check=True)


# A held background voice must not inherit a canceled jingle envelope.
held = bytearray(raw)
held[640:647] = bytes([255]*6 + [0])
held[696:703] = bytes([0, 1, 0, 0, 0, 0, 0])
held[4736:5248] = struct.pack("<hh", 2048, 2048)*128
held_bank = pack(bytes(held), songs)
assert render({0: jingle + 1}, 2, held_bank)[1]
check_return(held_bank, {0: jingle + 1, 4: play}, 4, (0,)*16)
check_return(held_bank, {0: jingle + 1, 4: stop, 6: play}, 6, (0,)*16)

# A mute during a jingle cuts the saved kick until its next trigger.
check_return(bank, {0: play, 91: jingle + 2, 120: layers, 180: layers + 255},
             2139, (0,)*165 + a[256:264])

# Honor the last boundary even if the restored song is paused mid-row.
for timing, blocks in [(beat, 1), (bar, 2)]:
    source = pack(bytes(raw), songs[:2] + [dict(songs[2], order=[2]*blocks)])
    end = 91 + 2048*blocks
    check_return(source, {0: play, 80: pause, 91: jingle + 2,
                          end-1: scene + timing + 1}, end, b[:32])
# The eight-row jingle ends on a beat while the saved song resumes on a bar.
check_return(bank, {0: play, 4096: jingle + 2, 4100: scene + bar + 1},
             6144, b[:32])
print("PASS held-voice retry, saved mute and final jingle boundaries", flush=True)

# Use the full diagnostic mix for the RTL comparison.
mix = bytearray((root / "fixture.bank").read_bytes())
mix[640 + 2*56 + 6] = 1
full = pack(bytes(mix), songs)
burst = {i: 0x03000001 for i in range(50, 12000, 240)}
burst.update({0: play, 17: scene + beat + 2, 18: scene + beat + 1,
              400: pause, 500: resume, 1300: jingle + 2, 1500: 0x06000a60,
              2048: layers + 0x41, 3200: layers + 255, 3550: 0x040000ff,
              4010: scene + bar, 8800: stop, 8900: resume, 9000: play})
count = 12000
plain = render(burst, count, full)
burst[700] = 0x03000014
without_jingle = render({t: w for t, w in burst.items() if t != 1300}, count, full)
pcm = render(burst, count, full)
assert pcm[:1300] == without_jingle[:1300] and pcm[1300] != without_jingle[1300]
first = next(i for i in range(count) if plain[i] != pcm[i])
assert first == 701
assert any(x != y for x, y in zip(plain[800:1000], pcm[800:1000]))
ref = root / "scene.raw"
ref.write_bytes(struct.pack(f"<{count}I", *pcm))
rails = sum(x in (-32768, 32767) for x, in struct.iter_unpack("<h", ref.read_bytes()))
print(f"warning response {first-700} frames, rail samples {rails}", flush=True)
assert rails == 0
if host_only:
    sys.exit(0)
image = root / "scene-test.bin"
image.write_bytes((root / "scene.bin").read_bytes()[:6144] + full + bytes(1000))
for fast in ("1", "0"):
    subprocess.run([root / "obj/Vprobe", image, ref, events, str(count), fast], check=True)

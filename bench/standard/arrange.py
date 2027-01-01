"""Revoice the two SoundV game cues for the standard scene firmware."""
import array
import json
from pathlib import Path
import struct
import subprocess
import sys
import wave

sys.path.insert(0, "bench")
from multi import pack

RATE = 48000
FRAMES = RATE * 21

# Milliseconds on the request clock. Changes can wait for a beat or bar.
EVENTS = [
    (0, 0x01000000),
    (2700, 0x14000001),  # underground reflections
    (3000, 0x03000001),  # descending sword
    (4500, 0x03000005),  # rising sweep
    (6000, 0x03000007),  # hit
    (6100, 0x03000014),  # warning
    (6150, 0x03000001),
    (6200, 0x03000008),
    (7100, 0x130001C5),  # lead, bass and drums at 7.5 s
    (8700, 0x130001FF),  # restore at 9 s
    (8900, 0x14000000),  # outdoors
    (9600, 0x03000009),  # boss explosion
    (11200, 0x11000201),  # town at bar boundary, 12 s
    (14100, 0x12000102),  # cadence on beat, 14.4 to 15.9 s
    (17100, 0x03000011),
    (18800, 0x0605DC00),  # fade to zero over 1500 ms
    (20300, 0x07000000),
    (20400, 0x03000001),
]


def resample(data, length):
    # Convert the 6 kHz source transients to 24 kHz with linear interpolation.
    x = list(struct.unpack("<768b", data)) + [0]
    return bytes((((4 - j) * a + j * b) // 4) & 255
                 for a, b in zip(x, x[1:]) for j in range(4)).ljust(length, b"\0")


def metal(length, seed):
    # Render the game engine's noise source into short and long cymbal tails.
    result = bytearray()
    previous = 0
    for i in range(length):
        seed = (seed * 1664525 + 1013904223) & 0xffffffff
        n = (seed >> 24) - 128
        result.append(((n - previous) * (length - i)**3 // (2 * length**3)) & 255)
        previous = n
    return bytes(result)


def arrange(bank, out):
    if len(bank) != 10048 or sys.byteorder != "little":
        raise ValueError("expected the 10048-byte little-endian game bank")
    pitch = bank[64:448]
    waves = [struct.unpack_from("<256b", bank, 448 + i*256) for i in range(4)]
    chords = bank[3008:3136]
    score = list(struct.iter_unpack("<6B", bank[3136:]))
    rows = bytearray()
    plan = []
    # One-based source bars. The ending also serves as a one-shot stinger.
    sections = [(*range(1, 9), *range(25, 33), *range(57, 65)),
                (65, 66, 67, 68), (64,)]
    for song, bars in enumerate(sections):
        start = len(rows) // 56
        for bar in bars:
            for i in range((bar - 1)*16, bar*16):
                melody, answer, bass, chord, arp, drums = score[i]
                triad = (chord & 127)*4
                lo, _, hi = chords[triad+1:triad+4]
                # Bass carries the root. Keep the outside chord tones.
                rows.extend((melody, answer, bass, arp, lo, hi, drums & 15))
        period = struct.unpack_from("<H", bank, (song == 1)*8 + 4)[0]
        plan.append(dict(id=song, loop=0, period=period,
                         order=list(range(start, len(rows)//56))))
    if len(rows) > 3584:
        raise ValueError("source score exceeds 512 rows")
    raw = bytearray(pitch + bank[448:704] + rows.ljust(3584, b"\0"))
    # Timbre, left gain and right gain for each of the six parts.
    for index, left, right in [(1, 93, 95), (1, 55, 26), (2, 68, 68),
                               (0, 16, 39), (3, 38, 13), (1, 10, 36)]:
        for value in waves[index][::2]:
            raw.extend(struct.pack("<hh", left * value, right * value))
    raw.extend(resample(bank[1472:2240], 3896))
    raw.extend(resample(bank[2240:3008], 4400))
    raw.extend(metal(1616, 1))
    raw.extend(metal(8416, 137))
    packed = pack(bytes(raw), plan)
    patterns, refs = struct.unpack_from("<HH", packed, 640)
    print(f"{len(packed)} bank bytes, {patterns}/58 patterns, {refs}/256 entries")
    out.mkdir(parents=True, exist_ok=True)
    (out / "source.bank").write_bytes(raw)
    (out / "packed.bank").write_bytes(packed)
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    (out / "events.txt").write_text("".join(f"{ms*48} {word:08x}\n"
                                            for ms, word in EVENTS))


def render(out, exe):
    events = (out / "events.txt").read_text().splitlines(True)
    (out / "bgm.txt").write_text("".join(s for s in events if s.split()[1][:2] != "03"))
    for name, schedule in [("bgm", "bgm.txt"), ("mix", "events.txt")]:
        pcm = subprocess.check_output([exe, str(FRAMES), out / schedule],
                                      input=(out / "packed.bank").read_bytes())
        samples = array.array("h", pcm)
        if len(pcm) != FRAMES * 4 or min(samples) <= -32768 or max(samples) >= 32767:
            raise ValueError("incomplete or clipped stereo demo")
        print(name, "sample range", min(samples), max(samples))
        (out / (name + ".raw")).write_bytes(pcm)
        with wave.open(str(out / (name + ".wav")), "wb") as stream:
            stream.setparams((2, 2, RATE, 0, "NONE", ""))
            stream.writeframes(pcm)


if __name__ == "__main__":
    if sys.argv[1] == "--render":
        render(Path(sys.argv[2]), sys.argv[3])
    else:
        arrange(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]))

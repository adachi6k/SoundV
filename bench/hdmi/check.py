"""Decode the actual 10-bit words presented to the three OSER10s."""
from collections import Counter
from pathlib import Path
import struct
import sys
import subprocess
import wave
import zlib

out = Path(sys.argv[1] if len(sys.argv)>1 else "build/hdmi")
raw = (out / "tmds.raw").read_bytes()
terc = [0x29c, 0x263, 0x2e4, 0x2e2, 0x171, 0x11e, 0x18e, 0x13c,
        0x2cc, 0x139, 0x19c, 0x2c6, 0x28e, 0x271, 0x163, 0x2c3]


def guard(blue, red):
    return struct.pack("<I", blue | (0x133 << 10) | (red << 20)) * 2


def ecc(word, length):
    parity = 0
    for i in range(length):
        parity = (parity >> 1) ^ (0x83 if (parity ^ (word >> i)) & 1 else 0)
    assert parity == 0, (hex(word), length)


def packet(pos):
    header = 0
    body = [0] * 4
    for bit, word in enumerate(struct.unpack_from("<32I", raw, pos)):
        b, g, r = (terc.index((word >> n) & 1023) for n in (0, 10, 20))
        header |= ((b >> 2) & 1) << bit
        for i in range(4):
            body[i] |= (((g >> i) & 1) | (((r >> i) & 1) << 1)) << (bit * 2)
    ecc(header, 32)
    for w in body:
        ecc(w, 64)
    return header & 0xffffff, body


def decode_audio():
    starts = []
    words = memoryview(raw).cast("I")
    for i in range(2, len(words)):
        if words[i-1] >> 10 == 0x4cd33 and words[i-2] >> 10 == 0x4cd33 and (words[i] >> 10) & 1023 in terc:
            starts.append(i*4)
    counts = Counter()
    pcm = []
    for pos in sorted(starts):
        header, body = packet(pos)
        kind = header & 255
        counts[kind] += 1
        if kind == 1:
            assert body[0].to_bytes(8, "little")[1:7] == bytes.fromhex("006978001800")
        if kind == 2:
            for i, w in enumerate(body):
                if header & (256 << i):
                    assert not w & 0xff0000ff
                    pcm.append(((w >> 8) & 65535) | ((w >> 16) & 0xffff0000))
    print("HDMI packet types", counts, "samples", len(pcm))
    assert all(counts[k] for k in (1, 2, 0x82, 0x84))
    rows = [line.split() for line in (out / "pcm.txt").read_text().splitlines()]
    times = [int(t) for t, _, _ in rows]
    assert all(b - a in (562, 563) for a, b in zip(times, times[1:]))
    samples = [int(s, 16) for _, _, s in rows]
    # Eight already enqueued frames precede each new command.
    modes = ["1"] * 8 + [m for _, m, _ in rows[:-8]]
    assert set(modes) == {"1", "2", "4", "8", "7"}
    ref = subprocess.check_output(["build/screen/combo.ref"], text=True, input="\n".join(modes))
    assert samples == [int(word, 16) for word in ref.split()]
    first = samples.index(pcm[0], 700)
    assert 700 < first < 850 and len(pcm) > 7800
    assert samples[first:first + len(pcm)] == pcm and len(samples) - first - len(pcm) < 12
    with wave.open(str(out / "hdmi.wav"), "wb") as wav:
        wav.setparams((2, 2, 48000, 0, "NONE", ""))
        wav.writeframes(struct.pack(f"<{len(pcm)}I", *pcm))


def channel(code):
    data = (code ^ (255 if code & 512 else 0)) & 255
    return (data ^ (data << 1) ^ (0 if code & 256 else 254)) & 255


def chunk(name, payload):
    return (struct.pack(">I", len(payload)) + name + payload +
            struct.pack(">I", zlib.crc32(name + payload)))


def video():
    marker = guard(0x2cc, 0x2cc)
    lines = []
    pos = raw.find(marker)
    while pos != -1:
        lines.append(pos + 8)
        pos = raw.find(marker, pos + 8)
    print("Video lines", len(lines))
    for scene in range(5):
        start = (2 * scene + 1) * 858 * 525 * 4
        frame = [p for p in lines if start <= p < start + 858 * 525 * 4]
        assert len(frame) == 480
        buf = bytearray()
        for i, p in enumerate(frame):
            assert p == frame[0] + i * 858 * 4
            buf.append(0)
            for w in struct.unpack_from("<720I", raw, p):
                buf.extend(channel(w >> n) for n in (20, 10, 0))
        offset = (48 + 72 + scene * 40 + 12) * 2161 + 1 + 104 * 3
        assert buf[offset:offset+3] == bytes.fromhex("39e6be")
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 720, 480, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(buf)) + chunk(b"IEND", b""))
        (out / f"scene{scene}.png").write_bytes(png)


decode_audio()
video()
print("PASS HDMI")

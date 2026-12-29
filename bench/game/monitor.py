"""Render the host demo's pitch trace and measured stereo peaks at 30 fps."""

import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


@lru_cache(None)
def font(n, b):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans"
        + ("-Bold" if b else "Mono")
        + ".ttf",
        n,
    )


def txt(x, y, s, c, n=16, b=False, a="lm"):
    d.text((x, y), s, font=font(n, b), fill=c, anchor=a)


def box(x, y, w, h, c, r=0):
    d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=c)


bg = "#101724"
white = "#edf5fa"
dim = "#9fb3cc"
mint = "#50efcb"
colors = [mint, "#ffab77", "#70baff", "#fed665", "#df9bff"]
out = Path(sys.argv[1])
pcm = np.fromfile(out / "demo.raw", "<i2").reshape(-1, 1600, 2).astype(float)
trace = np.loadtxt(out / "notes.txt", int)
if trace.shape != (len(pcm), 12):
    raise ValueError("Expected one voice snapshot per 1600 stereo frames")
duration = len(trace) / 30
command = [
    sys.argv[2],
    "-v",
    "error",
    "-y",
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-s",
    "960x480",
    "-r",
    "30",
    "-i",
    "-",
    "-i",
    out / "demo.wav",
    "-c:v",
    "libx264",
    "-threads",
    "4",
    "-preset",
    "veryfast",
    "-crf",
    "16",
    "-pix_fmt",
    "yuv420p",
    "-c:a",
    "aac",
    "-b:a",
    "192k",
    "-movflags",
    "+faststart",
    out / "demo.mp4",
]
with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
    for f, v in enumerate(trace):
        im = Image.new("RGB", (960, 480), bg)
        d = ImageDraw.Draw(im)
        txt(24, 31, "SoundV", white, 29, True)
        txt(165, 32, "PART MONITOR", mint, 17)
        txt(935, 31, "48 kHz   /   16-bit stereo", dim, 17, False, "rm")
        box(24, 58, 912, 1, "#354860")
        for i, label in enumerate(["Lead", "Answer", "Bass", "Arpeggio", "Chord"]):
            y = 74 + i * 55
            c = colors[i]
            notes = set(v[i : i + 1] if i < 4 else v[4:7]) - {0}
            box(24, y, 912, 51, "#1c293b", 6)
            box(25, y + 9, 4, 33, c if notes else "#405169", 2)
            txt(40, y + 25, label, white, 17, True)
            nt = " ".join(
                ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][
                    q % 12
                ]
                + str(q // 12 - 1)
                for q in sorted(notes)
            )
            txt(148, y + 25, nt or "—", c if notes else dim, 15)
            x = 251
            for k in range(24, 96):
                if k % 12 in (1, 3, 6, 8, 10):
                    continue
                box(x, y + 7, 15, 37, c if k in notes else "#cbd6e3", 2)
                if k in notes:
                    box(x + 4, y + 34, 7, 7, bg, 3)
                x += 16
            x = 251
            for k in range(24, 96):
                if k % 12 not in (1, 3, 6, 8, 10):
                    x += 16
                    continue
                box(x - 5, y + 7, 10, 23, "#0a101b", 1)
                if k in notes:
                    box(x - 4, y + 7, 8, 21, c, 1)
        for i, n in enumerate(["KICK", "SNARE", "HAT", "SFX"]):
            x = 25 + 100 * i
            box(x, 364, 12, 12, "#ffa45e" if v[i + 8] else "#36485f", 3)
            txt(x + 19, 370, n, dim, 15)
        for j, z in enumerate(np.max(abs(pcm[f]), axis=0)):
            y = 355 + j * 18
            txt(490, y + 6, "LR"[j], dim, 14)
            for k in range(39):
                box(
                    508 + k * 11,
                    y,
                    9,
                    11,
                    (mint if k < 33 else "#ffb25e")
                    if z > 32768 * 10 ** ((k - 38) / 19)
                    else "#28394e",
                    1,
                )
        txt(
            24,
            411,
            "Mountain pass" if v[7] == 1 else "Town" if v[7] else "Outro",
            white,
            17,
            True,
        )
        txt(935, 411, f"{f / 30:04.1f}  /  {duration:.1f} s", white, 16, False, "rm")
        box(24, 430, 912, 4, "#334359")
        box(24, 430, 1 + int(f * 911 / max(1, len(trace) - 1)), 4, mint)
        txt(24, 456, "C reference audio   /   Offline visualization", dim, 15)
        if f == min(310, len(trace) - 1):
            im.save(out / "monitor.png")
        encoder.stdin.write(im.tobytes())
if encoder.returncode:
    raise SystemExit(encoder.returncode)

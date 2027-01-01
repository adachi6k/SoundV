"""Render the scene mixer trace and actual left/right peaks at 30 fps."""
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


@lru_cache(None)
def font(size, bold):
    family = "Sans-Bold" if bold else "SansMono"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVu{family}.ttf", size)


def text(x, y, label, color, size=16, bold=False, anchor="lm"):
    draw.text((x, y), label, fill=color, font=font(size, bold), anchor=anchor)


def box(x, y, w, h, color, radius=0):
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=radius, fill=color)


bg, panel, edge = "#0d1323", "#172339", "#30425b"
white, dim, mint = "#f3f7ff", "#a2bad2", "#5df5c4"
colors = (mint, "#ffc477", "#77bfff", "#ff9cbc", "#c7a4ff", "#94e3f2")
names = ("Lead", "Answer", "Bass", "Arpeggio", "Chord L", "Chord R")
songs = ("Skyline Ridge", "Town", "Jingle", "Effects only")
notes = "C C# D D# E F F# G G# A A# B".split()
black = {1, 3, 6, 8, 10}
out = Path(sys.argv[1])
pcm = np.fromfile(out / "mix.raw", "<i2").reshape(-1, 1600, 2).astype(float)
trace = np.loadtxt(out / "trace.txt", int)
if trace.shape != (len(pcm), 20):
    raise ValueError("Expected 20 trace fields per 1600 stereo frames")

command = [sys.argv[2], "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "960x540", "-r", "30", "-i", "-", "-i", out / "mix.wav",
           "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "16",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags",
           "+faststart", out / "demo.mp4"]
with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
    for f, v in enumerate(trace):
        im = Image.new("RGB", (960, 540), bg)
        draw = ImageDraw.Draw(im)
        song, beat, queued, muted = v[:4]
        text(24, 33, "SoundV", white, 30, True)
        text(176, 35, "SCENE PLAYER", mint, 16)
        text(471, 35, "UNDERGROUND" if v[19] else "OUTDOORS", mint, 16, anchor="mm")
        text(935, 33, "48 kHz  /  16-bit stereo", dim, 16, anchor="rm")
        box(24, 62, 912, 1, edge)
        text(24, 91, songs[song], white, 22, True)
        caption = {17: "Next bar  /  Town", 18: "Next beat  /  Jingle",
                   19: "Layer change queued"}.get(queued)
        if not caption:
            if v[18] and song != 3:
                caption = f"Fade  /  {100 - v[18] * 100 // 255:3d}%"
            elif muted:
                caption = "Lead, bass & drums"
            elif song == 2:
                caption = "Auto return  /  Town"
        text(935, 91, caption or "", mint, 17, anchor="rm")
        for k in range(16):
            active = song != 3 and k == (beat - 1) % 16
            box(379 + k * 13, 85, 10, 12, mint if active else edge, 2)

        for i, (label, color) in enumerate(zip(names, colors)):
            y = 118 + i * 45
            q = v[i + 4]
            box(24, y, 912, 41, panel, 5)
            box(24, y + 6, 4, 29, color if q else edge, 2)
            text(40, y + 21, label, white if q else dim, 16, True)
            name = notes[q % 12] + str(q // 12 - 1) if q else "–"
            text(173, y + 21, "MUTE" if muted & (1 << i) else name, color if q else dim)
            for sharps in (False, True):
                x = 251
                for key in range(24, 96):
                    if key % 12 in black:
                        if sharps:
                            box(x - 5, y + 5, 10, 19, color if key == q else bg, 1)
                    else:
                        if not sharps:
                            box(x, y + 5, 15, 31, color if key == q else "#d8e1ed", 2)
                            if key == q:
                                box(x + 5, y + 26, 5, 5, bg, 2)
                        x += 16
        for i, part in enumerate(("Kick", "Snare", "Hat", "Crash", "FX 1", "FX 2", "FX 3", "FX 4")):
            x, y = 25 + 107 * (i % 4), 407 + 25 * (i // 4)
            box(x, y - 6, 12, 12, "#ffb570" if v[i + 10] else edge, 3)
            text(x + 20, y, part, white if v[i + 10] else dim)
        for j, peak in enumerate(np.max(np.abs(pcm[f]), axis=0)):
            y = 407 + 25 * j
            text(488, y, "LR"[j], dim)
            for k in range(39):
                on = peak > 32768 * 10 ** ((k - 38) / 19)
                box(509 + 11 * k, y - 6, 9, 12,
                    (mint if k < 35 else "#ffb570") if on else edge, 1)
        box(24, 464, 912, 4, edge)
        box(24, 464, 1 + int(f * 911 / (len(trace) - 1)), 4, mint)
        text(24, 500, "C reference audio   /   Offline visualization", dim, 15)
        text(935, 500, f"{f / 30:04.1f}  /  {len(trace) / 30:.1f} s", white, 16, anchor="rm")
        if f == 183:
            im.save(out / "monitor.png")
        encoder.stdin.write(im.tobytes())
if encoder.returncode:
    raise SystemExit(encoder.returncode)

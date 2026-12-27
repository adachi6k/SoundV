"""Check 10 fps RGB thumbnails and stereo PCM against the five test modes."""
import base64
from itertools import groupby
import io
from pathlib import Path
import sys
import wave

import numpy as np

NAMES = ["PCM", "PSG", "FM", "ADPCM", "MIX"]
WINDOW = 24000


def read_pcm(source):
    with wave.open(source, "rb") as f:
        if f.getparams()[:3] != (2, 2, 48000):
            raise ValueError("Expected 48 kHz stereo PCM16")
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2).astype(float)


def spectrum(block):
    bins = np.abs(np.fft.rfft(block * np.hanning(WINDOW)[:, None], axis=0))
    bins[:3] = 0
    return bins / np.maximum(1, np.linalg.norm(bins, axis=0))


def selected_rows(video):
    # Identify the illuminated row by its background, avoiding the text.
    strip = video[:, :, 28:31, 1]
    green = np.stack([strip[:, y:y+8].mean(axis=(1, 2)) for y in range(31, 81, 10)], axis=1)
    if np.median(np.ptp(green, axis=1)) < 15:
        raise SystemExit("No highlight detected")
    return green.argmax(axis=1)


def check(root, preview):
    video = np.fromfile(root / "live.rgb", dtype=np.uint8).reshape(-1, 120, 180, 3)
    audio = read_pcm(str(root / "live.wav"))
    data = preview.read_text().split("audio/wav;base64,")[1].split('"')[0]
    reference = read_pcm(io.BytesIO(base64.b64decode(data)))
    models = np.stack([spectrum(reference[i:i+WINDOW]) for i in range(24000, len(reference), 96096)])
    print(len(video), "frames,", len(audio), "stereo pairs, peak", abs(audio).max(axis=0))
    delta = audio[:, 0] - audio[:, 1]
    print("L-R peak", abs(delta).max(), "RMS", round(delta.std(), 3))
    if delta.std() < 2:
        print("Channels nearly identical. Stereo separation unconfirmed.")
    scenes = selected_rows(video)
    pos = 0
    passed = []
    for scene, group in groupby(scenes):
        start = pos
        pos += len(list(group))
        if pos - start < 12:
            continue
        mid = (pos + start) * 2400
        block = audio[mid-WINDOW//2:mid+WINDOW//2]
        if len(block) != WINDOW:
            continue
        match = (models * spectrum(block)).sum(axis=1)
        offset = 24000 + scene * 96096
        mono = spectrum(reference[offset:offset+WINDOW].mean(axis=1, keepdims=True))
        mono_match = (mono * spectrum(block.mean(axis=1, keepdims=True))).sum()
        print(f"{start/10:.1f}–{pos/10:.1f} s", NAMES[scene],
              "L/R RMS", np.round(block.std(axis=0), 1),
              "spectral cosine", np.round(match[scene], 3),
              "mono cosine", round(mono_match, 3))
        if (np.all(match.argmax(axis=0) == scene) and np.all(match[scene] > 0.7)
                and np.all(block.std(axis=0) > 10)):
            passed.append(scene)
    if set(passed) != set(range(5)) or any((b-a) % 5 != 1 for a, b in zip(passed, passed[1:])):
        raise SystemExit("Five-mode sequence not confirmed")
    print("PASS five-mode HDMI capture")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))

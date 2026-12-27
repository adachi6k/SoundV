"""Check only the error indicator and diagnostic oscillator, never the CPU synth."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_capture import read_pcm, selected_rows

root = Path(sys.argv[1])
video = np.fromfile(root / "live.rgb", dtype=np.uint8).reshape(-1, 120, 180, 3)
audio = read_pcm(str(root / "live.wav"))
rows = selected_rows(video)
green = video[:, 14, 28:154:4, 1]
if not np.all((green[:, 3] > 100) & (green[:, 2] < 100)):
    raise SystemExit("Expected error with playback disabled")
seen = set()
for index in range(5, len(rows) - 5):
    scene = rows[index]
    if scene in seen or not np.all(rows[index-5:index+6] == scene):
        continue
    middle = index * 4800
    block = audio[middle-12000:middle+12000]
    if len(block) != 24000:
        continue
    target = (512 + 256 * int(scene)) * 48000 / 65536
    bins = np.abs(np.fft.rfft(block * np.hanning(len(block))[:, None], axis=0))
    measured = 2 * bins.argmax(axis=0)
    rms = block.std(axis=0)
    print("row", scene + 1, "Hz", target, "measured", measured, "RMS", rms.round(1))
    if np.all(abs(measured - target) < 4) and np.all(rms > 10):
        seen.add(scene)
if len(seen) != 5:
    raise SystemExit("Diagnostic tones not confirmed")
print("PASS diagnostic oscillator only")

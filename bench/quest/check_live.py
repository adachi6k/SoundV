"""Detect scene and sound changes independently in the 138K recording."""
from pathlib import Path
import wave
import numpy as np

out = Path("build/quest")
frames = np.fromfile(out / "live.rgb", "u1").reshape(-1, 120, 180, 3).astype(float)
assert len(frames) >= 95
# The upper horizon changes colour only at the gate.
sky = frames[:, 32:50, 48:132].mean(axis=(1, 2))
gates = np.flatnonzero(np.linalg.norm(np.diff(sky, axis=0), axis=1) > 15) + 1
print("scene transitions (s)", gates / 5)
print("sky range", sky.min(axis=0).round(1), sky.max(axis=0).round(1))
assert len(gates) >= 3
with wave.open(str(out / "live.wav")) as f:
    assert f.getparams()[:3] == (2, 2, 48000)
    samples = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2)
audio = samples.mean(axis=1)
print("audio peak", abs(audio).max(), "L-R RMS", np.diff(samples.astype(float)).std())
preview = np.fromfile(out.parent / "game/demo.raw", "<i2").reshape(-1, 2).mean(axis=1)
fft_len = 1 << (len(audio) + 24000).bit_length()
spectrum = np.fft.rfft(audio, fft_len)
total = np.r_[0., np.cumsum(audio**2)]


def detect(name, start, size, threshold):
    ref = preview[start:start+size]
    dot = np.fft.irfft(spectrum * np.fft.rfft(ref, fft_len).conj(), fft_len)
    energy = total[size:] - total[:-size]
    score = dot[:len(energy)] / np.sqrt(np.maximum(energy, 1) * np.sum(ref**2))
    peaks = []
    while score.max() > threshold:
        i = score.argmax()
        peaks.append((round(i/48000, 3), round(float(score[i]), 3)))
        score[max(0,i-24000):i+24000] = 0
    print(name, sorted(peaks))
    return [t for t,_ in peaks]


ridge = detect("pass", 0, 24000, .77)
bay = detect("bay", 417600, 24000, .77)
slash = detect("slash", 888000, 4800, .38)
assert ridge and bay and slash
# Match the destination, not just the existence of a nearby cue.
# The 5 fps sample grid gives 200 ms resolution.
# A manual gate may interrupt the automatic scene before 500 ms.
short_bay = detect("bay (100 ms)", 417600, 4800, .95)
short_pass = detect("pass (100 ms)", 0, 4800, .95)
matches = []
for g, end in zip(gates, [*gates[1:], len(frames)]):
    candidates = bay if sky[g, 0] > 110 else ridge
    if end-g < 3:
        candidates = short_bay if sky[g, 0] > 110 else short_pass
    delta = min(abs(g/5-t) for t in candidates)
    if delta <= .25:
        matches.append(g)
print("matched transitions", len(matches), "of", len(gates))
assert len(matches) >= 5 and len(gates) == len(matches)
# Three gold indicators at the top right. Check an entire auto-play cycle.
shards = frames[:, 9:12, 137:160, 0].mean(axis=(1, 2))
assert any(all(np.any(abs(shards[a:b] - level) < 16)
               for level in (55, 100, 145, 190))
           for a,b in zip(gates, gates[1:]))
print("PASS HDMI scenes, BGM, slash and shard collection")

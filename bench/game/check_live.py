"""Compare the two BGM cues and control transitions with the C preview."""
from pathlib import Path
import wave
import numpy as np

root = Path('build/game')
rate = 48000
with wave.open(str(root / 'capture.wav')) as f:
    assert f.getparams()[:3] == (2, 2, rate)
    data = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2)
ref = np.fromfile(root / 'demo.raw', '<i2').reshape(-1, 2).mean(axis=1)
mono = data.mean(axis=1)
start = np.flatnonzero(abs(mono) > 150)[0]
clip = data[start:start+22*rate]
x = clip.mean(axis=1)
print('start', start/rate, 'peak', abs(x).max(), 'L-R RMS', np.diff(clip.astype(float)).std())


def spectrum(samples):
    blocks = samples.reshape(-1, 4800)
    mag = abs(np.fft.rfft(blocks * np.hanning(4800)))
    return mag / np.maximum(1, np.linalg.norm(mag, axis=1, keepdims=True))


def rms(samples):
    return np.mean(samples**2)**.5


scores = (spectrum(x[:len(ref)]) * spectrum(ref)).sum(axis=1)
for a, b in [(0,30),(30,33),(45,60),(60,63),(75,84),(87,111),(111,114),
             (135,159),(159,178),(185,187)]:
    assert np.median(scores[a:b]) > .95, (a, b)
    assert .9 < rms(x[4800*a:4800*b])/rms(ref[4800*a:4800*b]) < 1.1, (a, b)
    print(a/10, b/10, 'median', round(np.median(scores[a:b]),4),
          'rms ratio',round(rms(x[4800*a:4800*b])/rms(ref[4800*a:4800*b]),3))
for a,b in [(85,86),(180,184),(185,187),(193,200),(202,210),(212,219)]:
    level = rms(x[4800*a:4800*b])
    if a in (85, 180, 202):
        assert level < 10, (a, b)
    else:
        assert level > 100, (a, b)
    print(a/10,b/10,'rms', round(rms(x[4800*a:4800*b]),2))
with wave.open(str(root / 'live.wav'), 'wb') as f:
    f.setparams((2,2,rate,0,'NONE',''))
    f.writeframes(clip.tobytes())

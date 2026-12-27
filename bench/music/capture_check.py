"""Compare a full physical capture with the independent host render."""
from pathlib import Path
import argparse
import wave
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('root', type=Path, nargs='?', default=Path("build/music"))
parser.add_argument('--audio-only', action='store_true')
args = parser.parse_args()
root = args.root
ref = np.fromfile("build/music/music.raw", "<i2").reshape(-1,2).mean(axis=1)
with wave.open(str(root/"live.wav")) as f:
    assert f.getparams()[:3] == (2,2,48000)
    pcm = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1,2).astype(float)
signal = pcm.mean(axis=1)
print(len(pcm), 'pairs, peak', abs(pcm).max(axis=0),
      'L-R RMS', round((pcm[:,0]-pcm[:,1]).std(),2))
assert len(signal) >= len(ref)
# Find loop phase by matching short-time energy, then check pitches independently.
def envelope(x):
    return np.linalg.norm(x[:len(ref)].reshape(-1,480),axis=1)

corr = np.fft.irfft(np.fft.rfft(envelope(signal)) * np.fft.rfft(envelope(ref)).conj())
lag = int(corr.argmax())
print('loop origin', lag/100, 'seconds (modulo 42)')
def spectrum(x):
    m = np.abs(np.fft.rfft(np.hanning(len(x))*x))
    return m / max(np.linalg.norm(m), 1)

for a,b,name in [(0,24,'Minuet'),(25,41,'Rag')]:
    scores = []
    for t in range(0,len(signal)-24000,24000):
        start = (t-480*lag)%len(ref)
        if a*48000 <= start and start+24000 <= b*48000:
            scores.append(spectrum(signal[t:t+24000]) @ spectrum(ref[start:start+24000]))
    print(name, len(scores), 'windows, median spectral cosine', round(np.median(scores),3))
    assert len(scores) >= (b-a)*2-2 and np.median(scores) > .90
if args.audio_only:
    print("PASS recital audio only")
    raise SystemExit(0)
video = np.fromfile(root/"live.rgb", "u1").reshape(-1,120,180,3)
assert len(video) >= 420
# Use the background at the right edge, outside both labels.
green = video[:,:,149:152,1]
choice = green[:,40:48].mean((1,2)) > green[:,28:36].mean((1,2))
clock = (np.arange(len(video))*10-lag)%4200
agreement = (choice == (clock>=2500)).mean()
print('title agreement',round(agreement,3))
assert agreement > .95
print('PASS recital capture')

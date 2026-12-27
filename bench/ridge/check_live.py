"""Find the downbeat in the physical capture and compare all 96 seconds."""
from pathlib import Path
import wave

import numpy as np

root = Path('build/ridge')
ref = np.fromfile(root/'ridge.raw','<i2').reshape(-1,2).mean(axis=1)
with wave.open(str(root/'capture.wav')) as f:
    assert f.getparams()[:3]==(2,2,48000)
    data = np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)
signal = data.mean(axis=1)
assert len(signal)>len(ref)


def envelope(x):
    return np.sqrt(np.mean(x[:len(x)//240*240].reshape(-1,240)**2,axis=1))


bins = envelope(signal)
exact = envelope(ref)
lag = int(np.argmax(np.correlate(bins-bins.mean(),exact-exact.mean(),mode='valid'))) * 240
# Refine the start on the first half second.
first = ref[:24000]
segment = signal[lag-480:lag+24480]
assert len(segment)==24960
lag += int(np.abs(np.correlate(segment,first,mode='valid')).argmax()) - 480
take = data[lag:lag+len(ref)]
assert len(take)==len(ref)


def fingerprints(x):
    a = np.abs(np.fft.rfft(x.reshape(-1,12000)*np.hanning(12000)))
    return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1)


scores = (fingerprints(take.mean(axis=1))*fingerprints(ref)).sum(axis=1)
print('start',lag/48000,'peak',abs(take.astype(int)).max(axis=0),
      'L-R RMS',round(np.diff(take.astype(float),axis=1).std(),2))
print('spectral cosine, min / 5% / median',np.quantile(scores,[0,.05,.5]).round(4))
for i in range(0,96,12):
    print(i,'s',round(np.median(scores[i*4:(i+12)*4]),4))
assert np.median(scores)>.96 and np.quantile(scores,.05)>.9
with wave.open(str(root/'live.wav'),'wb') as f:
    f.setparams((2,2,48000,0,'NONE',''))
    f.writeframes(take.tobytes())

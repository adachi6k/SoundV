"""Save one complete firmware loop as stereo PCM and check headroom."""
from pathlib import Path
import base64
import json
import wave
import numpy as np

out = Path("build/music")
music = np.fromfile(out/"music.raw", "<i2").reshape(-1, 2)
assert len(music) == 42 * 48000
for name, start, end in [('minuet',0,24), ('maple-leaf-rag',25,41), ('recital',0,42)]:
    data = music[start*48000:end*48000]
    peak = np.abs(data.astype(int)).max()
    rms = data.std(axis=0)
    assert 4000 < peak < 25000 and np.all(rms > 700)
    assert (data[:,0] != data[:,1]).any()
    print(name, len(data), 'peak', peak, 'RMS', rms.round(2))
    with wave.open(str(out/(name+'.wav')), 'wb') as f:
        f.setparams((2, 2, 48000, 0, 'NONE', ''))
        f.writeframes(data.tobytes())
assert not music[24*48000:25*48000].any()
assert not music[41*48000:].any()


template = Path("bench/music/recital.html").read_text()
keys = (out/"keys.hex").read_text().splitlines()[:336]
peaks = np.abs(music.astype(int)).reshape(-1,1920,2).max(axis=1)
page = template.replace('__KEYS__', json.dumps(keys)).replace('__PEAKS__', json.dumps(peaks.tolist()))
wav = base64.b64encode((out/'recital.wav').read_bytes()).decode()
(out/'recital.html').write_text(page.replace('__AUDIO__', wav))

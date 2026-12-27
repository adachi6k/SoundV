"""Package the unmodified fixed-point output and verify the mix."""
import base64
import json
import wave
from pathlib import Path

import numpy as np
from score import arrange

out = Path('build/ridge')
x = np.fromfile(out/'ridge.raw','<i2').reshape(-1,2)
assert len(x)==48000*96
peak = abs(x.astype(int)).max(axis=0)
assert np.all(peak<32767) and np.all(x.std(axis=0)>2000)
assert abs(np.corrcoef(x.T)[0,1])<.99
print('peak',peak,'rms',x.std(axis=0).round(1))
with wave.open(str(out/'skyline-ridge.wav'),'wb') as w:
    w.setparams((2,2,48000,0,'NONE',''))
    w.writeframes(x.tobytes())

template = Path('bench/ridge/player.html')
if template.exists():
    levels = abs(x.reshape(-1,1600,2)).max(axis=1)
    page = template.read_text().replace('@LEVELS@',json.dumps(levels.tolist()))
    page = page.replace('@SCORE@',json.dumps(arrange()))
    audio = base64.b64encode((out/'skyline-ridge.wav').read_bytes()).decode()
    (out/'skyline-ridge.html').write_text(page.replace('@WAV@',audio))

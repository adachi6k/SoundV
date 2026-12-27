"""Compare the recorded FM test after changing the combo command to 4."""
from pathlib import Path
import subprocess
import wave

import numpy as np

capture = Path("build/loader/combo")
with wave.open(str(capture/"live.wav")) as f:
    assert f.getparams()[:3] == (2, 2, 48000)
    pcm = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2)
reference = subprocess.check_output(["build/screen/combo.ref"], text=True,
                                     input="4\n" * 48000)
ref = np.array([int(line, 16) for line in reference.splitlines()], dtype="<u4")
ref = ref.view("<i2").reshape(-1, 2)


def spectrum(block):
    mag = np.abs(np.fft.rfft(block.mean(axis=1) * np.hanning(len(block))))
    return mag / max(1, np.linalg.norm(mag))


assert len(pcm) >= 4 * 48000 and np.all(pcm.std(axis=0) > 100)
scores = [spectrum(ref) @ spectrum(pcm[i:i+48000])
          for i in range(0, len(pcm)-47999, 48000)]
print(len(pcm), "pairs, L/R RMS", pcm.std(axis=0).round(1),
      "mono spectral cosine", np.round(scores, 3))
assert np.median(scores) > .9
print("PASS combo FM")

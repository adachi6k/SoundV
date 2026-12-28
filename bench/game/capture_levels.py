"""Read-only diagnostics for the scripted game loader capture and host demo."""
from pathlib import Path
import wave

import numpy as np


def read_pcm(path):
    with wave.open(str(path)) as stream:
        if stream.getparams()[:3] != (2, 2, 48000):
            raise ValueError(f"Expected 48 kHz stereo PCM16 in {path}")
        data = stream.readframes(stream.getnframes())
    return np.frombuffer(data, "<i2").reshape(-1, 2).astype(float)


def rms(samples):
    return np.sqrt(np.mean(samples**2))


def main():
    root = Path("build/game")
    capture = read_pcm(root / "live.wav")
    reference = read_pcm(root / "demo.wav")
    if len(capture) < 21 * 48000 or len(reference) < 3 * 48000:
        raise ValueError("Expected the trimmed loader capture and game demo")
    for label, data in [("capture", capture), ("reference", reference)]:
        frames = data[:3 * 48000]
        print(f"{label} first 3 s L-R RMS {rms(frames[:, 0] - frames[:, 1]):.3f}")

    audio = capture.mean(axis=1)
    for start, stop in [(85, 86), (180, 184), (202, 210)]:
        quiet = audio[start * 4800:stop * 4800]
        print(f"{start/10:.1f}-{stop/10:.1f} s RMS {rms(quiet):.3f} peak {abs(quiet).max():.1f}")

    # Before the first effect, the two programs play the same opening.
    # Leave a 10 ms margin on either side for alignment within each block.
    mono = reference.mean(axis=1)
    for start in range(0, 3 * 48000, 24000):
        block = audio[start:start + 24000]
        ref = mono[start + 480:start + 24000 - 480]
        energy = np.r_[0.0, np.cumsum(block**2)]
        norm = np.sqrt((energy[len(ref):] - energy[:-len(ref)]) * (ref @ ref))
        score = np.correlate(block, ref, "valid") / np.maximum(norm, 1)
        lag = int(score.argmax()) - 480
        print(f"{start/48000:.1f} s lag {lag:+d} frames similarity {score.max():.5f}")


if __name__ == "__main__":
    main()

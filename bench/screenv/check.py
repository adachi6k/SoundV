"""Compare every published sample and every FIFO dequeue with the host C model."""
from collections import Counter, deque
from pathlib import Path
import struct
import subprocess
import sys
import wave

OUT = Path("build/screen")
RATE = 48000
CLOCK = 50000000
CASES = [("pcm", 1), ("combo", 2), ("combo", 4), ("combo", 8),
         ("combo", 7), ("combo", 15), ("combo", 31)]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def reference(image, modes):
    result = subprocess.run([OUT / (image + ".ref")], check=True, text=True,
                            input="".join(f"{m}\n" for m in modes), capture_output=True)
    return [int(x, 16) for x in result.stdout.splitlines()]


def wav(name, samples):
    with wave.open(str(OUT / name), "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", ""))
        f.writeframes(b"".join(struct.pack("<I", x) for x in samples))


def verify(trace, images, commands, fast):
    pending, fifo = deque(), deque()
    modes, frames, output, counts = [], [], [], Counter()
    mode = last = None
    starts = 0
    received = []
    for line in trace.splitlines():
        if not line.startswith("SV "):
            continue
        _, cycle, event, value = line.split()
        cycle, value = int(cycle), int(value, 16)
        if event == "run":
            require(not pending, "lost command during reload")
            fifo.clear()
            mode = last = None
            if value:
                starts += 1
                modes.append([])
                frames.append([])
        elif event == "offer":
            pending.append(value)
        elif event == "command":
            require(pending and pending.popleft() == value, "command mismatch")
            mode = value
            received.append(value)
        elif event == "push":
            require(mode is not None and len(fifo) < 8, "bad enqueue")
            modes[-1].append(mode)
            frames[-1].append((cycle, value))
            fifo.append((value, mode))
        elif event == "out":
            expected, played = fifo.popleft()
            require(value == expected, "dequeued PCM mismatch")
            if not fast and last is not None:
                require(cycle - last in (1041, 1042), "sample period")
            last = cycle
            counts[played] += 1
            output.append((cycle, value))
        else:
            raise RuntimeError(event)
    require(starts == len(images), "firmware count")
    require(not pending and received == commands, f"command order {received}")
    for image, sequence, writes in zip(images, modes, frames, strict=True):
        golden = reference(image, sequence)
        for i, (word, (_, actual)) in enumerate(zip(golden, writes, strict=True)):
            require(word == actual, f"{image}[{i}] {word:08x} != {actual:08x}")
    require(all(counts[m] >= 64 for m in commands), f"inactive modes {counts}")
    return frames, output, counts


def profile():
    preview = []
    print("firmware mode mean min max load_percent")
    for image, mode in CASES:
        run = subprocess.run([OUT / "sound-obj/Vsound", OUT / (image + ".bin"), str(mode)],
                             check=True, capture_output=True, text=True)
        frames, output, _ = verify(run.stdout, [image], [mode], True)
        require(len(output) == 1024, "sample count")
        times = [t for t, _ in frames[0]]
        delta = [b - a for a, b in zip(times, times[1:])]
        mean = sum(delta) / len(delta)
        print(image, mode, f"{mean:.2f}", min(delta), max(delta), f"{mean*RATE*100/CLOCK:.1f}")
        require(max(delta) <= CLOCK // RATE, "sample budget exceeded")
        # Longer host-only listening preview, with 10 ms ramps and 100 ms gaps.
        test = reference(image, [mode] * 28800)
        for i, word in enumerate(test):
            gain = min(480, i, len(test) - 1 - i)
            l, r = struct.unpack("<hh", struct.pack("<I", word))
            preview.append(((l * gain // 480) & 0xffff) | ((r * gain // 480) & 0xffff) << 16)
        preview.extend([0] * 4800)
    wav("preview.wav", preview)


def integrated():
    trace = (OUT / "run.log").read_text()
    require("PASS 3 frames," in trace, "video regression incomplete")
    frames, output, counts = verify(trace, ["pcm", "combo"], [1, 2, 4, 31, 31], False)
    # Restore silence during startup and reload. Keep each emitted word intact.
    samples = []
    for cycle, word in output:
        index = (cycle * RATE + CLOCK // 2) // CLOCK
        require(index >= len(samples), "duplicate audio sample")
        samples.extend([0] * (index - len(samples)))
        samples.append(word)
    wav("screenv.wav", samples)
    print("PASS RGB x3, pushes", [len(f) for f in frames], "output", len(output),
          "by mode", dict(counts), "startup/reload silence", len(samples) - len(output))


if __name__ == "__main__":
    {"profile": profile, "integrated": integrated}[sys.argv[1]]()

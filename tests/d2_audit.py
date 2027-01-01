"""Fixed public regressions for D2. Run via make d2-audit."""
from array import array
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, "bench")
from d2.bank import fixture
from d2_preview import commands as preview_commands
from multi import DEFAULT, pack

ROOT = Path("build/d2")
OUT = ROOT / "audit"
REPORT = ROOT / "audit.json"
FRAMES = 12000
WARNING = 6100
# Stereo s16le references for the RTL workload and the long host run.
STRESS_SHA = "444d913ee56b4b8f38510469d82f6776d2227bdfcf88d8e651884707349030f9"
HOST_SHA = "99822d331c20e8e46f55a3b95da741dcb4e6edf96b8d865684729ddad5af2afa"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def render(binary, bank, frames, commands, folder=OUT):
    path = folder / "events.txt"
    path.write_text("".join(f"{i} {w:08x}\n" for i, w in sorted(commands.items())))
    pcm = subprocess.check_output([ROOT / binary, str(frames), path], input=bank)
    check_samples(pcm, frames)
    return pcm


def check_samples(pcm, frames):
    require(len(pcm) == 4 * frames, "short or long reference PCM")
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    # For this signal even an exact rail hit is a regression.
    require(-32768 not in samples and 32767 not in samples, "PCM rail hit")


def probe(fast, pcm, commands, folder=OUT):
    frames = len(pcm) // 4
    result = subprocess.run(
        [ROOT / "obj/Vprobe", folder / "image.bin", folder / "pcm.raw",
         folder / "events.txt", str(frames), str(int(fast))],
        env=dict(os.environ, D2_AUDIT_TRACE="1"), stdout=subprocess.PIPE,
        text=True, check=True)
    return parse_trace(result.stdout, fast, pcm, commands)


def parse_trace(trace, fast, pcm, commands):
    cycles, levels, writes = [], [], {}
    for line in trace.splitlines():
        if line.startswith("WRITE "):
            _, index, timestamp, word = line.split()
            frame = int(index)
            require(frame not in writes and commands.get(frame) == int(word, 16),
                    f"unexpected command at {frame}")
            writes[frame] = int(timestamp)
        elif line.startswith("PCM "):
            _, index, timestamp, level, word = line.split()
            frame = len(cycles)
            require(int(index) == frame, "missing or duplicated frame")
            expected = int.from_bytes(pcm[4*frame:4*frame + 4], "little")
            require(int(word, 16) == expected, f"PCM mismatch at {frame}")
            cycles.append(int(timestamp))
            levels.append(int(level))
        elif line.startswith("PASS "):
            print(line, flush=True)
    require(writes.keys() == commands.keys(), "missing command")
    require(len(cycles) * 4 == len(pcm), "incomplete PCM trace")
    gaps = [b - a for a, b in zip(cycles, cycles[1:])]
    require(gaps and min(gaps) > 0, "invalid timestamps")
    if not fast:
        require(min(levels) >= 1 and max(levels) <= 8, "invalid FIFO level")
        require(all(g in (562, 563) for g in gaps) and
                all(a + b == 1125 for a, b in zip(gaps, gaps[1:])),
                "bad 27 MHz / 48 kHz cadence")
    return cycles, levels, writes, gaps


def performance(gaps):
    run = longest = 0
    for gap in gaps:
        run = run + 1 if 2 * gap > 1125 else 0
        longest = max(longest, run)
    return {"mean_cycles": round(sum(gaps) / len(gaps), 3),
            "max_cycles": max(gaps), "longest_over_budget": longest}


def preview(profile, renderer, raw, code):
    # Exercise the exact raw signals checked independently by the FFmpeg job.
    folder = OUT / "preview"
    folder.mkdir(exist_ok=True)
    inputs = Path("tests/fixtures/d2-preview")
    expected = json.loads((inputs / "sha256.json").read_text())[profile]
    scene = profile == "scene"
    plan = json.loads((inputs / "plan.json").read_text()) if scene else DEFAULT
    events = inputs / "events.txt" if scene else Path("bench/d2/stress.txt")
    frames = 96000
    tracks = preview_commands(events.read_text(), frames, plan, scene)
    bank = pack(raw, plan)
    require(sha256(bank).hexdigest() == expected["packed.bank"], "changed preview bank")
    image = code.ljust(6144, b"\0") + bank + bytes(1000)
    (folder / "image.bin").write_bytes(image)
    for name in ("bgm", "mix"):
        commands = {int(t): int(w, 16) for t, w in
                    (line.split() for line in tracks[name].splitlines())}
        pcm = render(renderer, bank, frames, commands, folder)
        require(sha256(pcm).hexdigest() == expected[name + ".raw"],
                f"changed {profile} {name} preview PCM")
        (folder / (name + ".raw")).write_bytes(pcm)
        if name == "mix":
            (folder / "pcm.raw").write_bytes(pcm)
            _, levels, _, _ = probe(False, pcm, commands, folder)
    return {"frames": frames, "sha256": expected, "rtl_track": "mix",
            "image_sha256": sha256(image).hexdigest(),
            "fifo_min_before_pop": min(levels)}


def main(profile):
    require(profile in ("scene", "multi"), "invalid D2 audit profile")
    OUT.mkdir(exist_ok=True)
    if REPORT.exists():
        REPORT.unlink()
    raw = fixture()
    renderer = "render-" + profile
    frames = 512 * 4022 * 2 + 1
    original = render("render", raw, frames, {0: 0x01000000})
    require(sha256(original).hexdigest() == HOST_SHA, "changed host reference")
    require(original == render(renderer, pack(raw, DEFAULT), frames, {0: 0x01000000}),
            "two-lap PCM mismatch")
    print(f"PASS {frames} host frames including two wraps", flush=True)

    # Three distinguishable blocks, one intro then two repeated blocks.
    source = bytearray(raw)
    source[640 + 56] = 37
    source[640 + 112] = 59
    bank = pack(bytes(source), [dict(id=0, order=[0, 1, 2], loop=1, period=256)])
    code = (ROOT / "audit-code.bin").read_bytes()
    require(0 < len(code) <= 6144, "invalid code length")
    image = code.ljust(6144, b"\0") + bank + bytes(1000)
    (OUT / "image.bin").write_bytes(image)
    # Four effect lanes, repeated fire and a warning just before wrap one.
    commands = {0: 0x01000000, 1: 0x03000001, 2: 0x03000002,
                3: 0x03000005, 4: 0x03000009}
    commands.update({i: 0x03000001 for i in range(240, FRAMES, 240)})
    dry = render(renderer, bank, FRAMES, commands)
    commands[WARNING] = 0x03000014
    pcm = render(renderer, bank, FRAMES, commands)
    require(sha256(pcm).hexdigest() == STRESS_SHA, "changed stress PCM")
    (OUT / "pcm.raw").write_bytes(pcm)
    changed = next((i // 4 for i, (a, b) in enumerate(zip(dry, pcm)) if a != b), None)
    require(changed is not None and WARNING <= changed <= WARNING + 4,
            "missing, early or late warning")
    _, _, _, gaps = probe(True, pcm, commands)
    cycles, levels, writes, _ = probe(False, pcm, commands)
    latency = cycles[changed] - writes[WARNING]
    require(latency > 0, "nonpositive effect latency")
    report = {
        "configuration": "Small DSP, dual port, 32 KiB, eight-frame FIFO",
        "verilator": subprocess.check_output(["verilator", "--version"], text=True).strip(),
        "rv32_compiler": subprocess.check_output(
            [os.environ.get("CROSS", "riscv64-unknown-elf-") + "gcc", "--version"],
            text=True).splitlines()[0],
        "lm_pin": Path("rtl/lm.env").read_text().split("LM_COMMIT=")[1].splitlines()[0],
        "preview": preview(profile, renderer, raw, code),
        "profile": profile, "clock_hz": 27000000, "sample_hz": 48000,
        "budget_cycles": 562.5, "host_frames": frames, "host_sha256": HOST_SHA,
        "rtl_frames_per_mode": FRAMES, "image_sha256": sha256(image).hexdigest(),
        "pcm_sha256": STRESS_SHA, "fast": performance(gaps),
        "wraps": [{"frame": i, "fast_cycles": gaps[i-1], "fifo_before_pop": levels[i]}
                  for i in (6144, 10240)],
        "fifo_min_before_pop": min(levels), "warning_frame": WARNING,
        "first_changed_frame": changed, "latency_cycles": latency,
        "latency_us": round(latency / 27, 3),
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(REPORT.read_text(), end="")


if __name__ == "__main__":
    main(sys.argv[1])

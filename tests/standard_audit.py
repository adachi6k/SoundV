"""Measure the shipped score separately from the synthetic regression."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from d2_audit import check_samples, performance, probe, render, require

BASE = Path("build/standard")
OUT = BASE / "audit"
MIX = "55a6358375bd385e4e7f0216ed4a9d6f10f8372ba892ad670b862a9043a2009d"
BGM = "425863440a32e0519122bc696cbb907dc23066bf5601c1ff769896b92492ebf0"


LOOPS = [
    "6dda84bd95d639c17d9df546b2109aba2d76871746554ea25aa8cc83aa8e069b",
    "42801d81166b4723803575be9fbece27696f3553b5c7fa24059b791c70609547",
]


def extended(name, pcm, events, fast):
    path = OUT / name
    path.write_bytes(pcm)
    return subprocess.check_output([
        "build/d2/obj/Vprobe", BASE / "soundv.bin", path, events,
        str(len(pcm) // 4), str(int(fast))], text=True).strip()


def audit(full):
    OUT.mkdir(parents=True, exist_ok=True)
    report = BASE / ("long.json" if full else "audit.json")
    report.unlink(missing_ok=True)
    bank = (BASE / "packed.bank").read_bytes()
    image = (BASE / "soundv.bin").read_bytes()
    require(len(image) == 32768 and image[6144:31768] == bank, "bank mismatch")
    shutil.copyfile(BASE / "soundv.bin", OUT / "image.bin")
    result = {"image_sha256": sha256(image).hexdigest(), "songs": []}
    for track, expected in (("mix", MIX), ("bgm", BGM)):
        pcm = (BASE / (track + ".raw")).read_bytes()
        check_samples(pcm, 1008000)
        require(sha256(pcm).hexdigest() == expected, track + " changed")
        result[track + "_sha256"] = expected
        if full and track == "mix":
            result["full_demo"] = [extended("demo.raw", pcm, BASE / "events.txt", fast)
                                   for fast in (False, True)]

    for song in json.loads((BASE / "plan.json").read_text())[:2]:
        require(song["loop"] == 0, "expected full song loop")
        length = len(song["order"]) * 8 * song["period"]
        pcm = render("render-standard", bank, 2 * length + 1,
                     {0: 0x10000000 | song["id"]}, OUT)
        row = {"id": song["id"], "host_frames": len(pcm) // 4,
               "sha256": sha256(pcm).hexdigest()}
        require(row["sha256"] == LOOPS[song["id"]], "two-loop PCM changed")
        if full:
            row["wrap"] = extended("wrap.raw", pcm[:4 * (length + 64)],
                                   OUT / "events.txt", False)
        result["songs"].append(row)

    # Use the exact shipped bank. Force changes near a row boundary while
    # retriggering effects, then measure the warning against a dry render.
    frames = 12000
    commands = {0: 0x01000000, 1: 0x03000002, 2: 0x03000005, 3: 0x03000009,
                4: 0x14000001, 8650: 0x14000000, 10001: 0x14000001,
                4499: 0x11000001, 6000: 0x12000002, 7000: 0x02000000,
                7100: 0x05000000, 9001: 0x11000000, 9300: 0x06001480}
    for i in range(240, frames, 240):
        commands.setdefault(i, 0x03000001)
    require(commands[6000] == 0x12000002, "jingle displaced by periodic fire")
    dry = render("render-standard", bank, frames, commands, OUT)
    warning = 6100
    commands[warning] = 0x03000014
    mix = render("render-standard", bank, frames, commands, OUT)
    changed = next(i // 4 for i, (a, b) in enumerate(zip(dry, mix)) if a != b)
    require(warning <= changed <= warning + 4, "late warning")
    (OUT / "pcm.raw").write_bytes(mix)
    _, _, _, gaps = probe(True, mix, commands, OUT)
    cycles, levels, writes, _ = probe(False, mix, commands, OUT)
    latency = cycles[changed] - writes[warning]
    require(latency > 0, "invalid latency")
    result["stress"] = dict(frames=frames, fast=performance(gaps),
                            fifo_min_before_pop=min(levels), warning_clocks=latency,
                            warning_us=round(latency / 27, 3))
    report.write_text(json.dumps(result, indent=2) + "\n")
    print(report.read_text())


if __name__ == "__main__":
    audit("--full" in sys.argv)

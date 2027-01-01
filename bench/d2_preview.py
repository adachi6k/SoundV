"""Build and listen to a shared D2 bank without changing the reference PCM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import wave

from d2.bank import fixture
from multi import DEFAULT, pack

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
ROOT = Path("build/d2")
EVENTS = Path("bench/d2/stress.txt")
RATE = 48000
PARTS = {"pitch.u32le": 384, "sine.s8": 256, "rows.u8": 3584, "waves.s16le": 3072,
         "kick.s8": 3896, "snare.s8": 4400, "hat.s8": 1616, "crash.s8": 8416}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def commands(text, frames, songs, scene):
    """Preserve absolute event times in both passes. Remove only effects."""
    ids = {s["id"] for s in songs}
    previous = -1
    music, mixed = [], []
    for line in text.splitlines():
        if not line.strip():
            continue
        stamp, code = line.split()
        frame, word = int(stamp), int(code, 16)
        check(previous < frame < frames, "events must be ordered and in range")
        previous = frame
        op, detail, value = word >> 24, (word >> 8) & 65535, word & 255
        valid = (op in (1, 2, 5, 7) and not (detail or value)
                 or op == 3 and detail == 0 and 1 <= value <= 20
                 or op == 16 and value in ids and detail <= (2 if scene else 0))
        if scene:
            valid |= (op == 4 and not detail or op == 6 and detail > 0
                      or op in (17, 18) and value in ids and detail <= 2
                      or op == 19 and detail <= 2)
        check(valid, f"invalid command {code} at frame {frame}")
        mixed.append(f"{frame} {word:08x}\n")
        if op != 3:
            music.append(mixed[-1])
    check(music, "missing music events")
    return {"bgm": "".join(music), "mix": "".join(mixed)}


def audio(path, *args):
    fmt = ["-f", "s16le", "-ar", str(RATE), "-ac", "2"] if path.suffix == ".raw" else []
    return subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-nostats", *fmt,
                           "-i", path, *args], check=True, stderr=subprocess.PIPE,
                          text=True, env={**os.environ, "LC_ALL": "C"}).stderr


def measure(path):
    log = audio(path, "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-")
    loudness = re.findall(r"\bI:\s*(-?\d+\.\d+) LUFS", log)
    peak = re.findall(r"\bPeak:\s*(-?\d+\.\d+) dBFS", log)
    check(loudness and peak and float(loudness[-1]) > -70,
          f"no measurable loudness for {path.name}")
    return {"lufs": float(loudness[-1]), "dbtp": float(peak[-1])}


def source_bank(args):
    if not args.parts:
        return args.bank.read_bytes() if args.bank else fixture()
    data = bytearray()
    for name, size in PARTS.items():
        chunk = (args.parts / name).read_bytes()
        check(len(chunk) == size, f"{name} needs {size} bytes")
        data.extend(chunk)
    return bytes(data)


def build(args, out):
    check(sys.byteorder == "little", "the C renderer needs a little-endian host")
    check(19200 <= args.frames <= (0xffffffff - 36) // 4, "duration outside 400 ms to RIFF size limit")
    if args.bank or args.parts or args.plan or args.events:
        check(args.origin and args.origin.strip(), "provide --origin for custom inputs")
    raw = source_bank(args)
    songs = json.loads(args.plan.read_text()) if args.plan else DEFAULT
    bank = pack(raw, songs)
    pattern_count, used = struct.unpack_from("<HH", bank, 640)
    source = (args.events or EVENTS).read_text()
    tracks = commands(source, args.frames, songs, args.profile == "scene")
    (out / "source.bank").write_bytes(raw)
    (out / "plan.json").write_text(json.dumps(songs, indent=2, sort_keys=True) + "\n")
    (out / "packed.bank").write_bytes(bank)
    renderer = ROOT / f"render-{args.profile}"
    info = {
        "origin": args.origin or "SoundV bench/d2/bank.py fixture and bench/d2/stress.txt",
        "profile": args.profile,
        "frames": args.frames,
        "format": "48000 Hz stereo s16le",
        "renderer_sha256": digest(renderer.read_bytes()),
        "ffmpeg": subprocess.check_output([FFMPEG, "-version"], text=True).splitlines()[0],
        "ram_bytes": {"engine_reservation": 6144, "bank": len(bank), "stack": 1000},
        "bank_bytes": {"pitch": 384, "sine": 256, "score": 3584,
                       "waves": 3072, "drums": 18328},
        "score": {"orders": used, "patterns": pattern_count,
                  "live_bytes": 68 + used + pattern_count*56,
                  "expanded_bytes": used*56},
    }
    if args.image:
        image = args.image.read_bytes()
        check(len(image) == 32768 and image[6144:31768] == bank,
              "RAM image size or embedded bank mismatch")
        info["image_sha256"] = digest(image)

    report = info["tracks"] = {}
    for name, events in tracks.items():
        path = out / f"{name}.txt"
        path.write_text(events)
        pcm = out / f"{name}.raw"
        with pcm.open("wb") as stream:
            subprocess.run([renderer, str(args.frames), path], input=bank,
                           stdout=stream, check=True)
        check(pcm.stat().st_size == args.frames * 4, "truncated PCM")
        report[name] = {"reference": measure(pcm)}

    # Reserve an extra 0.5 dB for meter rounding and integer quantization.
    refs = [r["reference"] for r in report.values()]
    target = round(min(-23.0, *(r["lufs"] - r["dbtp"] - 1.5 for r in refs)), 1)
    info["target_lufs"] = target
    levels = []
    for name, data in report.items():
        gain = round(target - data["reference"]["lufs"], 1)
        wav = out / f"{name}.wav"
        audio(out / f"{name}.raw", "-af", f"volume={gain}dB", "-bitexact",
              "-c:a", "pcm_s16le", wav)
        with wave.open(str(wav), "rb") as f:
            check(f.getparams()[:4] == (2, 2, RATE, args.frames), "WAV format mismatch")
        data["gain_db"] = gain
        level = data["preview"] = measure(wav)
        levels.append(level["lufs"])
        check(abs(level["lufs"] - target) <= 0.5 and level["dbtp"] <= -1.0,
              "preview outside loudness or true peak limits")
    check(max(levels) - min(levels) <= 0.5, "previews differ by more than 0.5 LU")
    info["sha256"] = {p.name: file_digest(p) for p in sorted(out.iterdir())}
    (out / "manifest.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("multi", "scene"), default="multi")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--bank", type=Path)
    source.add_argument("--parts", type=Path)
    for name in ["plan", "events", "image"]:
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--origin")
    parser.add_argument("--frames", type=int, default=96000)
    parser.add_argument("--name", default="preview")
    args = parser.parse_args()
    try:
        check(re.fullmatch(r"[A-Za-z0-9_-]+", args.name), "invalid output name")
        out = ROOT / "previews" / args.name
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            stage = Path(folder)
            info = build(args, stage)
            out.mkdir(parents=True, exist_ok=True)
            # Publish the manifest last. A failed check leaves the previous run intact.
            for filename in [*info["sha256"], "manifest.json"]:
                (stage / filename).replace(out / filename)
        print(out / "manifest.json", info["tracks"])
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()

"""Host-only checks for bank construction and D2 listening copies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

sys.path.insert(0, "bench")
from d2_preview import PARTS, ROOT, commands
from multi import DEFAULT


def run(*args, reject=""):
    result = subprocess.run([sys.executable, "-B", "bench/d2_preview.py", *args],
                            capture_output=True, text=True)
    if reject:
        assert result.returncode and reject in result.stderr, result.stderr
    else:
        assert result.returncode == 0, result.stderr


def test_events():
    tracks = commands("0 01000000\n7 03000014\n10 11000200\n", 11, DEFAULT, True)
    assert tracks["bgm"] == "0 01000000\n10 11000200\n"
    assert tracks["mix"] == "0 01000000\n7 03000014\n10 11000200\n"
    for text in ("0 10000001", "0 11000200", "0 03000015", "10 01000000",
                 "0 01000000\n0 03000001", "1 01000000\n0 03000001"):
        try:
            commands(text, 10, DEFAULT, False)
        except ValueError:
            continue
        raise AssertionError(text)


def test_preview(tmp):
    name = tmp.name
    out = ROOT / "previews" / name
    fixtures = Path("tests/fixtures/d2-preview")
    golden = json.loads((fixtures / "sha256.json").read_text())
    base = ["--name", name, "--frames", "96000"]
    run(*base)
    manifest = out / "manifest.json"
    before = manifest.read_bytes()
    data = json.loads(before)
    for filename, expected in golden["multi"].items():
        assert data["sha256"][filename] == expected
    assert sum(data["bank_bytes"].values()) == 25624
    assert sum(data["ram_bytes"].values()) == 32768
    assert data["score"]["live_bytes"] == 188
    for filename, expected in data["sha256"].items():
        assert hashlib.sha256((out / filename).read_bytes()).hexdigest() == expected
    bank = (out / "packed.bank").read_bytes()
    levels = []
    for label in ("bgm", "mix"):
        pcm = subprocess.check_output([ROOT / "render-multi", "96000",
                                       out / f"{label}.txt"], input=bank)
        assert pcm == (out / f"{label}.raw").read_bytes()
        with wave.open(str(out / f"{label}.wav")) as f:
            assert f.getparams()[:4] == (2, 2, 48000, 96000)
            assert f.readframes(96000) != pcm
        levels.append(data["tracks"][label]["preview"]["lufs"])
    assert abs(levels[0] - levels[1]) <= 0.5
    assert (out / "bgm.raw").read_bytes() != (out / "mix.raw").read_bytes()
    run(*base)
    assert before == manifest.read_bytes()

    raw = (out / "source.bank").read_bytes()
    offset = 0
    for part, size in PARTS.items():
        (tmp / part).write_bytes(raw[offset:offset+size])
        offset += size
    image = tmp / "test.bin"
    image.write_bytes(bytes(6144) + bank + bytes(1000))
    custom = [*base, "--parts", tmp, "--origin", "diagnostic", "--image", image]
    run(*custom)
    assert json.loads(manifest.read_bytes())["sha256"] == data["sha256"]
    good = manifest.read_bytes()
    run(*base, "--bank", out / "source.bank", reject="--origin")
    image.write_bytes(bytes(32768))
    run(*custom, reject="embedded bank mismatch")
    (tmp / "kick.s8").write_bytes(b"")
    run(*custom, reject="kick.s8")
    silent = tmp / "silent.bank"
    silent.write_bytes(bytes(25624))
    run(*base, "--bank", silent, "--origin", "zero", reject="no measurable loudness")
    run(*base, "--frames", "1073741824", reject="RIFF size limit")
    assert manifest.read_bytes() == good

    run(*base, "--profile", "scene", "--origin", "diagnostic",
        "--plan", fixtures / "plan.json", "--events", fixtures / "events.txt")
    scene = json.loads(manifest.read_bytes())
    for filename, expected in golden["scene"].items():
        assert scene["sha256"][filename] == expected
    assert scene["profile"] == "scene" and scene["score"]["orders"] == 4
    assert (out / "mix.txt").read_bytes() == (fixtures / "events.txt").read_bytes()
    bgm = [line for line in (out / "mix.txt").read_text().splitlines()
           if not line.split()[1].startswith("03")]
    assert (out / "bgm.txt").read_text().splitlines() == bgm
    for label in ("bgm", "mix"):
        pcm = subprocess.check_output([ROOT / "render-scene", "96000",
                                       out / f"{label}.txt"],
                                      input=(out / "packed.bank").read_bytes())
        assert pcm == (out / f"{label}.raw").read_bytes()
        assert scene["tracks"][label]["preview"]["dbtp"] <= -1


test_events()
(ROOT / "previews").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=ROOT / "previews", prefix="test_") as tmp:
    test_preview(Path(tmp))
print("PASS D2 bank parts, event times, raw PCM, loudness, hashes and rejection")

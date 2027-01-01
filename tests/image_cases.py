"""Create negative ELF fixtures from linked firmware and check host rejection."""
from pathlib import Path
import struct
import subprocess
import tempfile
import os
import sys
import zlib

bench = Path(__file__).resolve().parents[1] / "bench"
sys.path[:0] = [str(bench), str(bench / "loader")]
from test_loader import MockCable
from soundv_load import upload
from image import BASE, CPUS, DSP, EHDR, PHDR, PROFILES, SHDR, SMALL, check_reference, extract

root = Path("build/images")


def reject(data, profile, cpu, reason=None):
    try:
        extract(data, profile, cpu)
    except ValueError as error:
        if reason is not None:
            assert str(error) == reason, (reason, str(error))
        return
    raise AssertionError(f"unexpected acceptance for {profile} / {cpu}")


def section(data, label):
    """Locate one section in a known-good linked ELF before mutation."""
    header = EHDR.unpack_from(data)
    shoff, count, names = header[6], header[12], header[13]
    strings = SHDR.unpack_from(data, shoff + names * SHDR.size)
    table = data[strings[4]:strings[4] + strings[5]]
    for i in range(count):
        pos = shoff + i * SHDR.size
        fields = SHDR.unpack_from(data, pos)
        if table.startswith(label + b"\0", fields[0]):
            return pos, fields
    raise AssertionError(f"missing section {label!r}")


def metadata_offsets(data):
    _, note = section(data, b".note.soundv")
    _, attrs = section(data, b".riscv.attributes")
    off = note[4]
    assert struct.unpack_from("<III8s", data, off) == (7, 12, 1, b"SoundV\0\0")
    arch = data.index(b"rv32i", attrs[4], attrs[4] + attrs[5])
    return off + 20, arch


def marker_collision(data, raw, sound, bank, length):
    # Insert both markers in the final drum sample and keep the input valid.
    marker = b"SoundV\0\0rv32i"
    offset = length - len(marker)
    changed = bytearray(data)
    changed[sound + offset:sound + length] = marker
    ram = bytearray(raw)
    ram[bank + offset:bank + length] = marker
    descriptor, arch = metadata_offsets(data)
    struct.pack_into("<I", changed, descriptor + 8, zlib.crc32(ram))
    assert extract(changed, "d2", DSP) == ram
    assert metadata_offsets(changed) == (descriptor, arch)


def extra_section(data, kind, records):
    """Repurpose the compiler comment section under its noncanonical name."""
    pos, fields = section(data, b".comment")
    shoff = EHDR.unpack_from(data)[6]
    padding = bytes(-len(records) % 4)
    shift = len(records) + len(padding)
    result = bytearray(data[:shoff] + records + padding + data[shoff:])
    struct.pack_into("<I", result, 32, shoff + shift)
    SHDR.pack_into(result, pos + shift,
                   fields[0], kind, 0, 0, shoff, len(records), 0, 0, 4, 0)
    return result


def other_notes(data, records):
    return extra_section(data, 7, records)


def attribute_cases(data, damaged):
    _, fields = section(data, b".riscv.attributes")
    off, size = fields[4:6]
    attrs = data[off:off + size]
    damaged["attr-alias"] = extra_section(data, 0x70000003, attrs)
    # Add A to the ISA string and update both vendor and file record lengths.
    expanded = bytearray(attrs.replace(b"_zmmul", b"_a2p1_zmmul", 1))
    assert len(expanded) == size + 5
    struct.pack_into("<I", expanded, 1, len(expanded) - 1)
    struct.pack_into("<I", expanded, 12, len(expanded) - 11)
    damaged["attr-extra-a"] = extra_section(data, 0x70000003, expanded)


def lm_cases(data, damaged):
    # Check the minimum CPU independently of the preset and parser tables.
    assert SMALL == {"rv32i@2.1", "zmmul@1.0"}
    minimum = SMALL | {
        "zba@1.0", "zicond@1.0", "zilx@0.9:lxsb", "zilx@0.9:lxsw",
        "p@0.61:padd.h", "p@0.61:pmulh.h", "p@0.61:psrli.h",
        "p@0.61:sati", "p@0.61:pack",
    }
    assert CPUS["d2-min"] == minimum
    assert extract(data, "d2", minimum) == extract(data, "d2", DSP)
    target = Path("build/tests/images/d2-min.bin")
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, bench / "image.py", "d2", root / "d2.elf",
                    target, "--cpu", "d2-min"], check=True)
    assert target.read_bytes() == (root / "d2.bin").read_bytes()
    for feature in minimum:
        reject(data, "d2", DSP - {feature})
    for feature in ("rv32i@2.1", "zmmul@1.0", "zba@1.0", "zicond@1.0"):
        reject(data, "d2", (DSP - {feature}) | {feature.split("@")[0] + "@9.9"})
    for feature in ("zilx@0.9:lxsb", "p@0.61:pack"):
        reject(data, "d2", (DSP - {feature}) | {feature.replace("0.", "1.")})
    reject(data, "d2", (DSP - {"p@0.61:sati"}) | {"p@0.61"})

    pos, fields = section(data, b".note.lm.isa")
    _, typ, flags, addr, off, size, *_ = fields
    assert (typ, flags, addr, size) == (7, 0, 0, 128)
    assert struct.unpack_from("<III4sI", data, off) == (3, 111, 1, b"LM\0\0", 1)
    # A foreign record can precede an LM declaration in the same section.
    foreign = struct.pack("<III4s4s", 4, 3, 1, b"GNU\0", b"abc\0")
    assert extract(other_notes(data, foreign), "d2", DSP) == extract(data, "d2", DSP)
    lm = data[off:off + size]
    # Remove the section header and payload, keeping other section indices.
    missing = bytearray(data)
    missing[pos:pos + SHDR.size] = bytes(SHDR.size)
    missing[off:off + size] = bytes(size)
    damaged["lm-missing"] = missing
    damaged["lm-alias"] = other_notes(data, lm)
    damaged["lm-hidden"] = other_notes(data, foreign + lm.replace(b"lxsb", b"xxxx"))
    damaged["lm-truncated"] = other_notes(data, foreign + lm[:-4])
    damaged["lm-short-header"] = other_notes(data, foreign + lm[:8])
    for label, field, value in (
        ("misplaced", pos, 0), ("type", pos + 4, 1), ("allocated", pos + 8, 2),
        ("alignment", pos + 32, 1), ("short", pos + 20, size - 1),
        ("owner", off + 12, 0), ("version", off + 16, 2),
        ("length", off + 4, 112), ("kind", off + 8, 2),
    ):
        bad = bytearray(data)
        struct.pack_into("<I", bad, field, value)
        damaged["lm-" + label] = bad
    for label, old, new in (
        ("p-version", b"p@0.61", b"p@0.60"),
        ("zilx-version", b"zilx@0.9", b"zilx@0.8"),
        ("duplicate", b"lxsb", b"lxsw"),
        ("unknown", b"sati", b"xxxx"),
        ("full-p", b"p@0.61:pack", b"p@0.61\0xxxx"),
    ):
        bad = bytearray(data)
        bad[off:off + size] = data[off:off + size].replace(old, new, 1)
        assert bad != data
        damaged["lm-" + label] = bad


def cases(profile):
    data = (root / f"{profile}.elf").read_bytes()
    generation, capacity, bank, length = PROFILES[profile]
    cpu = DSP if generation in (2, 3, 4) else SMALL
    raw = extract(data, profile, cpu)
    assert len(raw) == capacity and not any(raw[bank + length:])
    assert raw == (root / f"{profile}.bin").read_bytes()
    assert raw == extract(data, profile, DSP)
    assert zlib.crc32(b"123456789") == 0xcbf43926
    original = raw if generation in (2, 3, 4) else raw[:bank + length]
    check_reference(raw, profile, original)
    invalid = [original[:-1], original + b"\0"]
    if generation in (2, 3, 4):
        invalid.append(original[:-1] + b"\x01")
    for bad in invalid:
        try:
            check_reference(raw, profile, bad)
        except ValueError:
            continue
        raise AssertionError("invalid raw comparison input")
    reject(raw, profile, cpu)
    for other in PROFILES.keys() - {profile}:
        reject(data, other, DSP)
    for feature in SMALL:
        reject(data, profile, cpu - {feature})

    header = EHDR.unpack_from(data)
    code, samples = [pos for pos in range(header[5], header[5] + header[10] *
                                         PHDR.size, PHDR.size)
                     if PHDR.unpack_from(data, pos)[0] == 1]
    entry = PHDR.unpack_from(data, code)[1]
    sound = PHDR.unpack_from(data, samples)[1]
    note, arch = metadata_offsets(data)
    damaged = {"short": data[:-1], "trailing": data + b"\0",
               "missing-bank": data[:sound], "header": data[:51]}
    for name, pos in {
        "class": 4, "endian": 5, "type": 16, "machine": 18, "entry": 24,
        "flags": 36, "phoff": 28, "shoff": 32, "load-type": code,
        "address": code + 12, "execute": code + 24, "code": entry,
        "bank": sound + length - 1, "bank-size": samples + 16,
        "note-owner": note - 8, "generation": note, "capacity": note + 4,
        "crc": note + 8, "arch": arch,
    }.items():
        bad = bytearray(data)
        bad[pos] ^= 1
        damaged[name] = bad
    for name, addr in (("overlap", BASE), ("outside", BASE + capacity)):
        bad = bytearray(data)
        fields = list(PHDR.unpack_from(data, samples))
        fields[2] = fields[3] = addr
        fields[7] = 1
        PHDR.pack_into(bad, samples, *fields)
        damaged[name] = bad
    pos, sound_note = section(data, b".note.soundv")
    off, size = sound_note[4:6]
    second = bytearray(data[off:off + size])
    second[20] ^= 1
    damaged["soundv-conflict"] = other_notes(data, second)
    for label, field in (("note-address", 12), ("note-alignment", 32)):
        bad = bytearray(data)
        struct.pack_into("<I", bad, pos + field, 1)
        damaged[label] = bad
    attribute_cases(data, damaged)
    if profile in ("d2multi", "d2scene"):
        # Prove reference checks run even when the edited image has a valid CRC.
        invalid = bytearray(raw)
        bad = bytearray(data)
        bad[sound + 708] = invalid[bank + 708] = 58
        struct.pack_into("<I", bad, note + 8, zlib.crc32(invalid))
        damaged["pattern-index"] = bad
        assert extract(data, profile, CPUS["d2-min"]) == raw
    if profile == "d2":
        marker_collision(data, raw, sound, bank, length)
        lm_cases(data, damaged)
    out = Path("build/tests/images") / profile
    out.mkdir(parents=True, exist_ok=True)
    reasons = {
        "note-owner": "incompatible generation or capacity",
        "generation": "incompatible generation or capacity",
        "capacity": "incompatible generation or capacity",
        "crc": "RAM CRC mismatch",
        "pattern-index": "invalid D2 song, pattern reference or score capacity",
        "note-address": "invalid NOTE",
        "note-alignment": "invalid NOTE",
        "arch": "missing or invalid RV32 architecture",
        "attr-alias": "invalid ISA attributes",
        "attr-extra-a": "invalid ISA attributes",
        "soundv-conflict": "SoundV note outside .note.soundv",
        "lm-missing": "undeclared: " + ", ".join(sorted(CPUS["d2-min"] - SMALL - {"zba@1.0"})),
        "lm-misplaced": "LM note outside .note.lm.isa",
        "lm-alias": "LM note outside .note.lm.isa",
        "lm-hidden": "LM note outside .note.lm.isa",
        "lm-truncated": "truncated note record",
        "lm-short-header": "truncated note header",
    }
    for name, bad in damaged.items():
        reject(bad, profile, cpu, reasons.get(name))
        (out / f"{name}.elf").write_bytes(bad)
    print(f"PASS {profile} round trip and {len(damaged)} negative ELF fixtures")


for key in PROFILES:
    cases(key)

# A game reference is shorter than the padded output. Never overwrite it.
with tempfile.TemporaryDirectory(dir="build") as tmp:
    reference = Path(tmp) / "reference.bin"
    original = Path("build/game/game.bin").read_bytes()
    reference.write_bytes(original)
    alias = Path(tmp) / "alias.bin"
    os.link(reference, alias)
    for dest in (reference, alias):
        result = subprocess.run([sys.executable, bench / "image.py", "game16",
                                 root / "game16.elf", dest, "--cpu", "small",
                                 "--compare", reference], capture_output=True)
        assert result.returncode and b"same input and output" in result.stderr
        assert reference.read_bytes() == original

# Exercise the existing 16 KiB receiver protocol without a board.
game = extract((root / "game16.elf").read_bytes(), "game16", SMALL)
cable = MockCable(corrupt=True)
try:
    upload(cable, game, 0)
except RuntimeError:
    assert cable.state == 5
else:
    raise AssertionError("bad receiver CRC accepted")
cable.corrupt = False
upload(cable, game, 0)
assert cable.state == 4 and cable.memory == game
print("PASS game16 ELF to raw ER2 CRC rejection and reload")

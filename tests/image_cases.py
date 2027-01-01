"""Create negative ELF fixtures from linked firmware and check host rejection."""
from pathlib import Path
import sys
import zlib

bench = Path(__file__).resolve().parents[1] / "bench"
sys.path[:0] = [str(bench), str(bench / "loader")]
from test_loader import MockCable
from soundv_load import upload
from image import BASE, DSP, EHDR, PHDR, PROFILES, SMALL, check_reference, extract

root = Path("build/images")


def reject(data, profile, cpu):
    try:
        extract(data, profile, cpu)
    except ValueError:
        return
    raise AssertionError(f"unexpected acceptance for {profile} / {cpu}")


def cases(profile):
    data = (root / f"{profile}.elf").read_bytes()
    generation, capacity, bank, length = PROFILES[profile]
    cpu = DSP if generation == 2 else SMALL
    raw = extract(data, profile, cpu)
    assert len(raw) == capacity and not any(raw[bank + length:])
    assert raw == (root / f"{profile}.bin").read_bytes()
    assert raw == extract(data, profile, DSP)
    assert zlib.crc32(b"123456789") == 0xcbf43926
    original = raw if generation == 2 else raw[:bank + length]
    check_reference(raw, profile, original)
    invalid = [original[:-1], original + b"\0"]
    if generation == 2:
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
    for feature in cpu:
        reject(data, profile, cpu - {feature})

    header = EHDR.unpack_from(data)
    code, samples = [pos for pos in range(header[5], header[5] + header[10] *
                                         PHDR.size, PHDR.size)
                     if PHDR.unpack_from(data, pos)[0] == 1]
    entry = PHDR.unpack_from(data, code)[1]
    sound = PHDR.unpack_from(data, samples)[1]
    note = data.index(b"SoundV\0\0") + 8
    damaged = {"short": data[:-1], "trailing": data + b"\0",
               "missing-bank": data[:sound], "header": data[:51]}
    for name, pos in {
        "class": 4, "endian": 5, "type": 16, "machine": 18, "entry": 24,
        "flags": 36, "phoff": 28, "shoff": 32, "load-type": code,
        "address": code + 12, "execute": code + 24, "code": entry,
        "bank": sound + length - 1, "bank-size": samples + 16,
        "note-owner": note - 8, "generation": note, "capacity": note + 4,
        "crc": note + 8, "arch": data.index(b"rv32i"),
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
    out = root / profile
    out.mkdir(exist_ok=True)
    for name, bad in damaged.items():
        reject(bad, profile, cpu)
        (out / f"{name}.elf").write_bytes(bad)
    print(f"PASS {profile} round trip and {len(damaged)} negative ELF fixtures")


for key in PROFILES:
    cases(key)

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

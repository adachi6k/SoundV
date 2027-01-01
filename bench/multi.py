"""Pack shared eight-row patterns from a validated single-song D2 bank."""
import json
from pathlib import Path
import struct
import sys

from d2.bank import validate

DEFAULT = [{"id": 0, "period": 4022, "loop": 0, "order": list(range(64))}]


def check(ok):
    if not ok:
        raise ValueError("invalid D2 song, pattern reference or score capacity")


def validate_multi(bank):
    check(len(bank) == 25624)
    count, used = struct.unpack_from("<HH", bank, 640)
    check(1 <= count <= 58 and 1 <= used <= 256)
    cursor = 0
    for i in range(8):
        period, start, length, loop = struct.unpack_from("<4H", bank, 644 + i*8)
        if i and not any((period, start, length, loop)):
            continue
        check(period >= 256 and start == cursor and loop < length)
        cursor += length
    check(cursor == used and max(bank[708:708+used]) < count)
    check(not any(bank[708+used:964]) and not any(bank[964+56*count:4224]))
    # Reuse the raw row and packed mix headroom checks.
    validate(bank[:640] + bank[964:4224] + bytes(324) + bank[4224:])


def pack(raw, songs):
    validate(raw)
    check(isinstance(songs, list) and 1 <= len(songs) <= 8)
    slots = {}
    for s in songs:
        check(isinstance(s, dict) and set(s) == {"id", "period", "loop", "order"})
        check(all(type(s[k]) is int for k in ("id", "period", "loop")))
        check(0 <= s["id"] < 8 and s["id"] not in slots)
        check(256 <= s["period"] <= 65535 and isinstance(s["order"], list))
        check(0 <= s["loop"] < len(s["order"]) <= 256)
        slots[s["id"]] = s
    check(0 in slots)
    table = bytearray(64)
    refs = bytearray()
    patterns = {}
    for i, s in sorted(slots.items()):
        check(len(refs) + len(s["order"]) <= 256)
        struct.pack_into("<4H", table, 8*i, s["period"], len(refs),
                         len(s["order"]), s["loop"])
        for p in s["order"]:
            check(type(p) is int and 0 <= p < 64)
            block = raw[640+56*p:696+56*p]
            refs.append(patterns.setdefault(block, len(patterns)))
    check(len(patterns) <= 58)
    score = (struct.pack("<HH", len(patterns), len(refs)) + table +
             refs.ljust(256, b"\0") + b"".join(patterns))
    bank = raw[:640] + score.ljust(3584, b"\0") + raw[4224:]
    validate_multi(bank)
    return bank


if __name__ == "__main__":
    source, code, output, *plan = sys.argv[1:]
    songs = json.loads(Path(plan[0]).read_text()) if plan else DEFAULT
    bank = pack(Path(source).read_bytes(), songs)
    engine = Path(code).read_bytes()
    check(0 < len(engine) <= 6144)
    Path(output).write_bytes((engine.ljust(6144, b"\0") + bank).ljust(32768, b"\0"))
    n, refs = struct.unpack_from("<HH", bank, 640)
    print(f"{n} patterns, {refs} references, {refs*56} -> {68+refs+n*56} live bytes")

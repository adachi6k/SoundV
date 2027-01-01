"""Validate a linked SoundV ELF32 against a known target and emit raw RAM."""
import argparse
import hashlib
import os
import runpy
from pathlib import Path
import struct
from types import SimpleNamespace
import zlib

BASE = 0x80000000
# Generation, RAM bytes, bank offset, bank length.
PROFILES = {
    "game16": (1, 16384, 4096, 10048),
    "game32": (1, 32768, 4096, 10048),
    "d2scene": (4, 32768, 6144, 25624),
    "d2multi": (3, 32768, 6144, 25624),
    "d2": (2, 32768, 6144, 25624),
}


# Use the release script directly, including when LM points outside build/.
def load_lm():
    root = Path(__file__).resolve().parents[1]
    tool = Path(os.environ.get("LM") or root / "build/goma-lm") / "scripts/lm_isa.py"
    digest = "10875ecb89265044d26aface84dea8973f8823473306b77912eadbb79b7f2f49"
    if not tool.is_file() or hashlib.sha256(tool.read_bytes()).hexdigest() != digest:
        raise SystemExit("Expected Goma LM v0.2.1 scripts/lm_isa.py. Run make lm or set LM.")
    return SimpleNamespace(**runpy.run_path(str(tool)))


lm = load_lm()
SMALL = {"rv32i@2.1", "zmmul@1.0"}
D2_EXTRA = {
    "zicond@1.0", "zilx@0.9:lxsb", "zilx@0.9:lxsw",
    "p@0.61:padd.h", "p@0.61:pmulh.h", "p@0.61:psrli.h",
    "p@0.61:sati", "p@0.61:pack",
}
D2_MIN = SMALL | {"zba@1.0"} | D2_EXTRA
CPUS = {**lm.CPUS, "d2-min": D2_MIN}
DSP = CPUS["small-dsp"]
EHDR = struct.Struct("<16sHHIIIIIHHHHHH")
PHDR = struct.Struct("<8I")
SHDR = struct.Struct("<10I")
NOTE = struct.Struct("<III8sIII")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_other_notes(notes):
    """Reject aliases of the SoundV owner in unrelated sections."""
    pos = 0
    while pos < len(notes):
        require(len(notes) - pos >= 12, "truncated note header")
        namesz, descsz, _ = struct.unpack_from("<III", notes, pos)
        owner = pos + 12
        pos = owner + ((namesz + 3) & ~3) + ((descsz + 3) & ~3)
        require(pos <= len(notes), "truncated note record")
        name = notes[owner:owner + namesz].split(b"\0", 1)[0]
        require(name != b"SoundV", "SoundV note outside .note.soundv")


def check_reference(data, profile, raw):
    generation, capacity, offset, size = PROFILES[profile]
    expected = offset + size if generation == 1 else capacity
    require(len(raw) == expected, "wrong raw firmware length")
    require(not any(raw[offset + size:]), "nonzero initial stack")
    require(data == raw.ljust(capacity, b"\0"), "ELF differs from raw firmware")


def extract(elf, profile, available):
    """Only accept the static, little-endian ILP32 layout built by this tree."""
    generation, capacity, bank, length = PROFILES[profile]
    standard = SMALL | {"zba@1.0"} if generation in (2, 3, 4) else SMALL
    require(len(elf) >= EHDR.size, "short ELF header")
    (ident, kind, machine, version, entry, phoff, shoff, flags, ehsize,
     phsize, phnum, shsize, shnum, names) = EHDR.unpack_from(elf)
    require(ident == b"\x7fELF\x01\x01\x01" + bytes(9) and
            (kind, machine, version, entry, flags) == (2, 243, 1, BASE, 0),
            "expected RV32 ILP32 executable at reset PC")
    start = phoff + phnum * phsize
    require((ehsize, phoff, phsize, shsize) ==
            (EHDR.size, EHDR.size, PHDR.size, SHDR.size) and
            0 < names < shnum and start <= shoff and
            shoff + shnum * shsize == len(elf), "invalid ELF tables")

    loads = []
    attributes = None
    for pos in range(phoff, start, phsize):
        typ, off, va, pa, size, mem, perm, align = PHDR.unpack_from(elf, pos)
        require(start <= off and off + size <= shoff, "segment file range")
        if typ == 0x70000003:  # PT_RISCV_ATTRIBUTES
            require(attributes is None and perm == 4, "invalid attributes")
            attributes = (off, size)
            continue
        require(typ == 1 and va == pa and 0 < size <= mem and
                align > 0 and not align & (align - 1) and
                (va - off) % align == 0, "invalid PT_LOAD")
        loads.append((va - BASE, off, size, mem, perm))
    require(len(loads) == 2, "expected engine and bank")
    code, samples = loads
    require(code[0] == 0 and code[2] >= 4 and code[3] <= bank and code[4] == 7
            and code[1] + code[2] <= samples[1], "invalid engine mapping")
    require(samples == (bank, samples[1], length, length, 4),
            "invalid bank mapping")

    sections = list(SHDR.iter_unpack(elf[shoff:]))
    strings = sections[names]
    require(strings[1] == 3 and strings[4] + strings[5] <= shoff, "string table")
    table = elf[strings[4]:strings[4] + strings[5]]
    crc = None
    arch = False
    extra = None
    for name, typ, flags, addr, off, size, _, _, alignment, _ in sections:
        end = table.find(b"\0", name)
        require(end >= name, "section name")
        label = table[name:end]
        if typ != 8:  # SHT_NOBITS occupies no file bytes.
            require(off + size <= shoff, "section range")
        if label == b".note.lm.isa":
            require(extra is None and typ == 7 and not flags and not addr and
                    alignment == 4 and off % 4 == 0 and off >= samples[1] + length,
                    "invalid or duplicate LM ISA section")
            extra = lm.decode_note(elf[off:off + size])
        elif label == b".note.soundv":
            require(crc is None and typ == 7 and size == NOTE.size and
                    flags == 0 and addr == 0 and alignment == 4 and off % 4 == 0 and
                    off >= samples[1] + length, "invalid NOTE")
            *meta, crc = NOTE.unpack_from(elf, off)
            require(meta == [7, 12, 1, b"SoundV\0\0", generation, capacity],
                    "incompatible generation or capacity")
        elif typ == 7:
            check_other_notes(elf[off:off + size])
        if typ == 0x70000003 or label == b".riscv.attributes":
            require(not arch and label == b".riscv.attributes" and
                    typ == 0x70000003 and attributes == (off, size),
                    "invalid ISA attributes")
            # Keep SoundV's GNU layout and stack contract. LM decodes the ISA.
            attrs = elf[off:off + size]
            require(attrs[16:19] == b"\x04\x10\x05" and attrs.find(b"\0", 19) == size - 1,
                    "unexpected attribute layout")
            require(lm.decode_arch(attrs) == standard, "unexpected compiler ISA")
            arch = True
    require(arch and crc is not None, "missing attributes or SoundV NOTE")
    minimum = D2_MIN if generation in (2, 3, 4) else SMALL
    declared = lm.check(elf, available, minimum=minimum)
    require(declared == minimum and extra == (D2_EXTRA if generation in (2, 3, 4) else None),
            "unexpected LM ISA requirements")
    ram = bytearray(capacity)
    for dest, off, size, _, _ in loads:
        ram[dest:dest + size] = elf[off:off + size]
    require(zlib.crc32(ram) == crc, "RAM CRC mismatch")
    if generation in (3, 4):
        from multi import validate_multi
        validate_multi(ram[bank:bank + length])
    return bytes(ram)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cpu", choices=CPUS, required=True)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    try:
        data = extract(args.source.read_bytes(), args.profile, CPUS[args.cpu])
        if args.compare:
            check_reference(data, args.profile, args.compare.read_bytes())
        for source in (args.source, args.compare):
            if source and args.output.exists():
                require(not args.output.samefile(source), "same input and output")
    except ValueError as error:
        parser.error(str(error))
    args.output.write_bytes(data)
    print(f"{args.profile}: {len(data)//4} words CRC32={zlib.crc32(data):08x}")

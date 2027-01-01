"""Validate a linked SoundV ELF32 against a known target and emit raw RAM."""
import argparse
from pathlib import Path
import struct
import zlib

BASE = 0x80000000
# Generation, RAM bytes, bank offset, bank length.
PROFILES = {
    "game16": (1, 16384, 4096, 10048),
    "game32": (1, 32768, 4096, 10048),
    "d2multi": (3, 32768, 6144, 25624),
    "d2": (2, 32768, 6144, 25624),
}
SMALL = {"rv32i", "zmmul"}
# Keep the hardware capabilities independent of the firmware's requirements.
D2_MIN = SMALL | {
    "zba", "zicond@1.0",
    "zilx@0.9:lxsb", "zilx@0.9:lxsw",
    "p@0.61:padd.h", "p@0.61:pmulh.h", "p@0.61:psrli.h",
    "p@0.61:sati", "p@0.61:pack",
}
DSP = D2_MIN | {
    "zilx@0.9:lxh", "zilx@0.9:lxw", "zilx@0.9:lxhu",
    "zilx@0.9:lxsh", "zilx@0.9:lxsbu", "zilx@0.9:lxshu",
}
D2_EXTRA = {
    "zicond@1.0", "zilx@0.9:lxsb", "zilx@0.9:lxsw",
    "p@0.61:padd.h", "p@0.61:pmulh.h", "p@0.61:psrli.h",
    "p@0.61:sati", "p@0.61:pack",
}
CPUS = {"small": SMALL, "d2-min": D2_MIN, "small-dsp": DSP}
EHDR = struct.Struct("<16sHHIIIIIHHHHHH")
PHDR = struct.Struct("<8I")
SHDR = struct.Struct("<10I")
NOTE = struct.Struct("<III8sIII")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_other_notes(notes):
    """Reject aliases of either reserved owner in unrelated sections."""
    pos = 0
    while pos < len(notes):
        require(len(notes) - pos >= 12, "truncated note header")
        namesz, descsz, _ = struct.unpack_from("<III", notes, pos)
        owner = pos + 12
        pos = owner + ((namesz + 3) & ~3) + ((descsz + 3) & ~3)
        require(pos <= len(notes), "truncated note record")
        name = notes[owner:owner + namesz].split(b"\0", 1)[0]
        require(name != b"SoundV", "SoundV note outside .note.soundv")
        require(name != b"LM", "LM note outside .note.lm.isa")


def lm_requirements(note):
    """Decode the LM supplement, independent of SoundV metadata."""
    require(len(note) >= 24, "short LM note")
    namesz, size, kind, owner, version = struct.unpack_from("<III4sI", note)
    require((namesz, kind, owner, version) == (3, 1, b"LM\0\0", 1),
            "unknown LM note or descriptor version")
    end = 16 + size
    require(size > 5 and len(note) == (end + 3) & ~3 and not any(note[end:]),
            "invalid LM descriptor size or padding")
    require(note[end - 1] == 0, "unterminated LM requirements")
    entries = note[20:end - 1].decode("ascii").split("\0")
    require(all(entries) and len(entries) == len(set(entries)),
            "empty or duplicate LM requirement")
    return set(entries)


def check_reference(data, profile, raw):
    generation, capacity, offset, size = PROFILES[profile]
    expected = offset + size if generation == 1 else capacity
    require(len(raw) == expected, "wrong raw firmware length")
    require(not any(raw[offset + size:]), "nonzero initial stack")
    require(data == raw.ljust(capacity, b"\0"), "ELF differs from raw firmware")


def extract(elf, profile, available):
    """Only accept the static, little-endian ILP32 layout built by this tree."""
    generation, capacity, bank, length = PROFILES[profile]
    standard = SMALL | {"zba"} if generation in (2, 3) else SMALL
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
            extra = lm_requirements(elf[off:off + size])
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
            # GNU file attributes: 16-byte stack alignment, then Tag_RISCV_arch.
            tag = b"rv32i2p1_zmmul1p0" + (b"_zba1p0" if generation in (2, 3) else b"")
            attrs = b"\x04\x10\x05" + tag + b"\0"
            vendor = b"riscv\0\x01" + struct.pack("<I", 5 + len(attrs)) + attrs
            expected = b"A" + struct.pack("<I", 4 + len(vendor)) + vendor
            require(elf[off:off + size] == expected, "unexpected compiler ISA")
            arch = True
    require(arch and crc is not None, "missing attributes or SoundV NOTE")
    # Check the linked program's exact declaration before checking the CPU.
    # A missing or weakened note must fail even on a more capable target.
    require(extra == (D2_EXTRA if generation in (2, 3) else None),
            "unexpected or missing LM ISA requirements")
    require((standard | (extra or set())) <= available, "missing target ISA")
    ram = bytearray(capacity)
    for dest, off, size, _, _ in loads:
        ram[dest:dest + size] = elf[off:off + size]
    require(zlib.crc32(ram) == crc, "RAM CRC mismatch")
    if generation == 3:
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

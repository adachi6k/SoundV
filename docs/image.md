# SoundV firmware in RISC-V ELF32

Use the [firmware toolchain](../examples/minimal/README.md) and Python 3.
The GNU linker builds a complete executable with symbols and a read-only
sound bank. The PC extracts a flat RAM image. No ELF parser, note or new
protocol is needed on the FPGA.

## Standard image

For the [standard music demo](standard.md), run the following from the
repository root. The ELF profile identifier remains `d2scene` to preserve
the generation 4 on-disk format.

```sh
make lm
make standard-image
riscv64-unknown-elf-readelf -h -l -A -n build/standard/soundv.elf
python3 bench/image.py d2scene build/standard/soundv.elf build/checked.bin --cpu small-dsp
cmp build/checked.bin build/standard/soundv.bin
```

Distribute the ELF with its section tables and notes intact. Upload
the checked 32,768-byte flat image, including padding, to 32 KiB Small DSP.

For your own score, use [standard-custom-image](d2-multi.md#build) and
the verified outputs in `build/custom/`. This supports room control.

## Diagnostic and compatibility builds

`make images` and `make image-test` build and exercise the profile matrix.
These targets can overwrite intermediate `build/images/` files.
Their generation 2–4 inputs default to diagnostic signals. For a local
bank, pass `D2_BANK=/path/to/music.bank` to those targets. See
[shared patterns](d2-multi.md) for score limits and `D2_PLAN`.

- `build/images/game16.elf`
- `build/images/game32.elf`
- `build/images/d2.elf`
- `build/images/d2multi.elf`
- `build/images/d2scene.elf` for [scene controls](d2-commands.md) without ROOM

Avoid recursive packaging. Older builds may still contain rejected test
files in subdirectories of `build/images/`. Intermediate `engine.elf`
files omit the bank and are unsuitable for loading.

## Choose the target independently

Supply the expected firmware profile and CPU from a known hardware build
or verified board identifier. The SoundV port cannot report these values.
Do not infer them from the incoming file. Each profile specifies a single
capacity. Reject unknown hardware and unsupported generations.

| Profile / matrix ELF stem | Generation | CPU | RAM bytes | Upload words | Bank offset | Bank bytes |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| game16 | 1 | small, d2-min or small-dsp | 16384 | 4096 | 4096 | 10048 |
| game32 | 1 | small, d2-min or small-dsp | 32768 | 8192 | 4096 | 10048 |
| d2scene | 4 | d2-min or small-dsp | 32768 | 8192 | 6144 | 25624 |
| d2multi | 3 | d2-min or small-dsp | 32768 | 8192 | 6144 | 25624 |
| d2 | 2 | d2-min or small-dsp | 32768 | 8192 | 6144 | 25624 |

Use `--cpu d2-min` for a target with RV32I, Zmmul, Zba and exactly
the eight supplemental requirements listed below. This capability preset
claims only LXSB and LXSW from Zilx. Use `--cpu small-dsp` for the full
eight RV32 Zilx instructions implemented by Small DSP. Both presets
require only the five listed P operations.

```sh
python3 bench/image.py d2scene build/standard/soundv.elf build/min.bin --cpu d2-min
```

Generation selects the bank and command ABI. The compiler attributes
require RV32I and Zmmul for generation 1 and additionally Zba for generations 2–4.
Generations 2–4 also require an LM instruction supplement. Match both against
capabilities provisioned independently from the ELF.

## LM ISA supplement

Generations 2–4 follow the [Goma LM v0.2.1 ELF specification](https://github.com/adachi6k/goma-lm/blob/v0.2.1/ELF.md).
The extractor loads [scripts/lm_isa.py](https://github.com/adachi6k/goma-lm/blob/v0.2.1/scripts/lm_isa.py)
from `build/goma-lm` or the checkout named by `LM`. It verifies the
script SHA-256 before loading. Use `make lm` first. With an older local
checkout, [select the new pin](../rtl/README.md) before rebuilding.
The LM checker combines standard attributes and the optional LM note.
SoundV passes a required minimum to `check` and also verifies the exact
split between attributes and supplements for each profile. Game images
require `rv32i@2.1` and `zmmul@1.0`. Generations 2–4 add `zba@1.0`
and the eight requirements below. Additional CPU capabilities such as
`zicsr@2.0` do not relax the image contract.
Earlier generation 2–4 executables without this note are rejected. Game16 and game32
use only standard attributes and carry no LM note.

Instructions encoded with `.insn` may be absent from `Tag_RISCV_arch`.
[The assembler](../bench/image.S) emits one non-allocated, four-byte
aligned SHT_NOTE section named `.note.lm.isa` outside all PT_LOAD ranges.
All integers are little-endian uint32. The owner is `LM` (namesz 3 with
NUL, padded to four bytes), type 1. The descriptor starts with version 1,
followed by nonempty ASCII requirements, each terminated by a NUL byte.
Order is immaterial. Each requirement is either `extension@major.minor`
or `extension@major.minor:instruction`. The descriptor size excludes
the final zero padding to a four-byte boundary.

Firmware generations 2–4 emit the following eight requirements (111 descriptor bytes).

```text
zicond@1.0
zilx@0.9:lxsb
zilx@0.9:lxsw
p@0.61:padd.h
p@0.61:pmulh.h
p@0.61:psrli.h
p@0.61:sati
p@0.61:pack
```

Only two of the eight RV32 Zilx instructions are needed. The five P
operations do not imply full P support. The PC rejects an absent,
duplicate, malformed, unknown or conflicting declaration, including
different draft versions. These builds must declare the exact
supplement above. A target may implement more instructions. The note
cannot weaken the standard attributes. A future compiler that also
advertises these extensions will need an explicit profile update.
The LM descriptor has no audio, RAM or CRC fields.

Only the single record in `.note.lm.isa` may declare LM requirements.
The extractor walks all records in other SHT_NOTE sections using the
four-byte alignment of this ELF profile. It rejects truncated records
and any LM or SoundV owner outside its canonical section, including a duplicate after an unrelated note.
Well-formed records from other owners are allowed.

## PC validation and extraction

[The extractor](../bench/image.py) accepts the narrow static ELF layout
built by this project with GNU GCC 13.2 and binutils 2.42. It checks ELF32,
little endian, ET_EXEC, EM_RISCV, ILP32 flags and entry PC 0x80000000.
Exactly one SHT_RISCV_ATTRIBUTES section is allowed. Its name must be
`.riscv.attributes` and its file range must match PT_RISCV_ATTRIBUTES.
The PC checks the GNU file attributes including the 16-byte stack alignment
and compiler ISA string. Other valid ELF layouts or toolchain attribute
encodings can require a reviewed update to this profile.

The linker emits two PT_LOAD segments with matching physical and virtual
addresses. The first starts at the reset PC and contains executable code,
data and BSS. It must end before or at the bank. The second maps exactly
the read-only bank in the table above. The PC checks addresses, lengths,
alignment and file ranges before copying the file-backed bytes into
zeroed RAM. This fills BSS, gaps and the stack reservation with zeros.

The SoundV metadata uses a non-allocated, four-byte aligned SHT_NOTE section at address zero
named `.note.soundv`. Its owner is `SoundV` (7 bytes including NUL, padded
to 8), type 1. The 12-byte descriptor contains three little-endian uint32
values in order, generation, RAM capacity in bytes and CRC-32 of the
complete reconstructed RAM. Neither the ELF headers nor this note go to
the device.

CRC-32/ISO-HDLC uses Python `zlib.crc32` (check value 0xcbf43926 for ASCII
`123456789`). Cover bytes [0, RAM capacity), including every zero and the
entire bank. The build compares the extracted bytes against the original
padded firmware. CRC covers the transfer payload only. It does not protect
debug information or authenticate executable code. Use trusted releases.

## Compatibility and recovery

- Existing `make game` and `make d2` still produce raw `build/game/game.bin`
  (14,144 bytes) and `build/d2/audio.bin` (32,768 bytes). The new extracted
  files under `build/images/` are always full capacity. Game32 still uses
  the original game stack below 16 KiB.
- Legacy flat files lack generation metadata. Use the raw API only for
  explicitly trusted inputs. Never retry a rejected ELF as raw firmware.
  Rebuild older prototypes from matching sources.
- Only upload after a successful extraction. Send the extracted bytes
  as little-endian words using the existing protocol. The [16 KiB ER2
  loader](loader.md) accepts the extracted game16 binary and checks the
  transfer CRC before RUN. Do not use it for 32 KiB. A receiver supporting
  larger images must verify the exact word count and CRC before starting.
- The [memory-mapped host API](../src/soundv_host.h) has no RAM readback.
  Preserve the [bounded recovery sequence](../rtl/README.md#host-recovery).
  Check sticky faults before RUN, record the stage, status and write count
  on failure and reload a known-good image from the beginning. A PC CRC
  cannot detect corruption after the PC sends the bytes.

## Regression data

`make image-test` reads the positive ELF at `build/images/<profile>.elf`
and writes rejected variants only to `build/tests/images/<profile>/`.
These test-only files cover mismatched generations,
capacity, machine and entry, malformed or overlapping segments, damaged
code, bank and CRC, truncation and trailing bytes. Tests also remove each
required feature independently and cross-check equal-capacity profiles.

Run `make lm` and `make boot-test` to test extracted game RAM in RTL on
both CPU presets at both capacities. After overflow, stalled firmware,
a full command FIFO or PCM starvation the host reloads it and checks the
reference PCM. `make package-test` repeats this on packaged RTL.

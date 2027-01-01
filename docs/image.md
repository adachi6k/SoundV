# SoundV firmware in RISC-V ELF32

Use the [firmware toolchain](../examples/minimal/README.md) and Python 3.
The GNU linker builds a complete executable with symbols and a read-only
sound bank. The PC extracts a flat RAM image. No ELF parser, note or new
protocol is needed on the FPGA.

```sh
make images
make image-test
riscv64-unknown-elf-readelf -h -l -A -n build/images/d2.elf
python3 bench/image.py d2 build/images/d2.elf build/checked.bin --cpu small-dsp
cmp build/checked.bin build/d2/audio.bin
```

For a local D2 bank, pass `D2_BANK=/path/to/music.bank` to make. Otherwise
the D2 image uses the diagnostic bank. Distribute the ELF files under
`build/images/` with their section tables and notes intact. Intermediate
`engine.elf` files omit the bank and are unsuitable for loading.

## Choose the target independently

Supply the expected firmware profile and CPU from a known hardware build
or verified board identifier. The SoundV port cannot report these values.
Do not infer them from the incoming file. Each profile specifies a single
capacity. Reject unknown hardware and unsupported generations.

| Profile / ELF stem | Generation | CPU | RAM bytes | Upload words | Bank offset | Bank bytes |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| game16 | 1 | small or small-dsp | 16384 | 4096 | 4096 | 10048 |
| game32 | 1 | small or small-dsp | 32768 | 8192 | 4096 | 10048 |
| d2 | 2 | small-dsp | 32768 | 8192 | 6144 | 25624 |

Generation binds the bank and command ABI to the required instructions.
Generation 1 needs RV32I and Zmmul. Generation 2 also requires Zba,
Zicond, Zilx draft 0.9 and the [five P draft 0.61 operations](d2.md#signal-path).
The compiler advertises RV32I and Zmmul plus Zba for D2. Instructions
encoded with `.insn` can be absent from `Tag_RISCV_arch`. Check the full
generation contract even when the attributes match. Incompatible opcode
or ABI changes require a new generation.

## PC validation and extraction

[The extractor](../bench/image.py) accepts the narrow static ELF layout
built by this project with GNU GCC 13.2 and binutils 2.42. It checks ELF32,
little endian, ET_EXEC, EM_RISCV, ILP32 flags and entry PC 0x80000000.
It checks the GNU file attributes including the 16-byte stack alignment
and compiler ISA string. Other valid ELF layouts or toolchain attribute
encodings can require a reviewed update to this profile.

The linker emits two PT_LOAD segments with matching physical and virtual
addresses. The first starts at the reset PC and contains executable code,
data and BSS. It must end before or at the bank. The second maps exactly
the read-only bank in the table above. The PC checks addresses, lengths,
alignment and file ranges before copying the file-backed bytes into
zeroed RAM. This fills BSS, gaps and the stack reservation with zeros.

The only SoundV-specific metadata is a non-allocated SHT_NOTE section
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

`make image-test` generates each positive ELF and 25 rejected variants
under `build/images/<profile>/`. They cover mismatched generations,
capacity, machine and entry, malformed or overlapping segments, damaged
code, bank and CRC, truncation and trailing bytes. Tests also remove each
required feature independently and cross-check equal-capacity profiles.

Run `make lm` and `make boot-test` to test extracted game RAM in RTL on
both CPU presets at both capacities. After overflow, stalled firmware,
a full command FIFO or PCM starvation the host reloads it and checks the
reference PCM. `make package-test` repeats this on packaged RTL.

# SoundV image format SVI1

Use `make images` with the [firmware tools](../examples/minimal/README.md).
This preserves both raw outputs and writes the following files in
`build/images/`. The default D2 bank is diagnostic. Set
`D2_BANK=/path/to/music.bank` on the same make invocation to replace it.

| File | Generation | RAM bytes | Words | Required ISA | Bank offset | Bank bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| game16.svi | 1 | 16384 | 4096 | 0x03 | 4096 | 10048 |
| game32.svi | 1 | 32768 | 8192 | 0x03 | 4096 | 10048 |
| d2.svi | 2 | 32768 | 8192 | 0x3f | 6144 | 25624 |

Generation identifies the firmware, bank and command ABI. It is independent
of container version and RAM capacity. The game engine keeps its stack
below the original 16 KiB boundary even on a 32 KiB target. D2 uses the
top of 32 KiB. A change to an incompatible instruction encoding, bank
layout or command ABI requires a new generation.

## Wire format

The file contains a 40-byte header followed by exactly one full RAM
payload. Each header field is an unsigned little-endian 32-bit word.
Reject extra bytes, short reads and unlisted combinations.

| Byte offset | Meaning |
| ---: | --- |
| 0 | ASCII `SVI1` (0x31495653) |
| 4 | Expected generation |
| 8 | RAM capacity in bytes |
| 12 | Required instruction mask |
| 16 | Entry PC, always 0x80000000 (payload byte zero) |
| 20 | Bank byte offset relative to payload |
| 24 | Bank byte length |
| 28 | Number of 32-bit upload writes |
| 32 | Payload CRC over file bytes [40, 40 + capacity) |
| 36 | Header CRC over file bytes [0, 36), including the payload CRC |

Both checksums use CRC-32/ISO-HDLC as in Python `zlib.crc32`, reflected
polynomial 0xedb88320, initial value and final XOR 0xffffffff. The check
value for ASCII `123456789` is 0xcbf43926. Include zero padding through
the final RAM byte. All bytes following the bank must be zero on disk.
Only the payload goes to RAM, in increasing order, low byte first.

Mask bits 0–5 are RV32I, Zmmul, Zba, Zicond, Zilx draft 0.9 and the
[Small DSP P draft 0.61 subset](d2.md#signal-path), respectively. The
last bit requires PMULH.H, PADD.H, PSRLI.H, SATI and PACK. The mask in
the file must match the table exactly. A host may have extra features.
Provision the capabilities from a known hardware build or a verified
board ID. The SoundV status port does not identify RAM or CPU features.
An unknown target must fail closed.

## Compatibility

| Input | Small 16 | DSP 16 | Small 32 | DSP 32 |
| --- | --- | --- | --- | --- |
| game16.svi | yes | yes | reject | reject |
| game32.svi | reject | reject | yes | yes |
| d2.svi | reject | reject | reject | yes |
| Raw .bin, unknown version or prototype | reject | reject | reject | reject |

The application must also expect the listed generation. Do not retry
a rejected file as raw firmware. The legacy `sv_load` API remains available
for explicitly trusted flat binaries. The 16 KiB ER2 loader still uses its
own transfer CRC and raw input. Never send a container to a raw loader.
Rebuild older prototypes from source with the matching released CPU.
The packer takes trusted build outputs and declares their profile. It
cannot infer an ISA from arbitrary executable bytes. CRC detects accidental
damage and provides no authentication.

## Host integration and recovery

Include [soundv_image.h](../src/soundv_image.h) and compile with
`-DSV_RAM_KIB=16` or `-DSV_RAM_KIB=32` to match the target. For example,
a 32 KiB Small DSP host expecting D2 can call

```c
sv_report r = sv_load_image(io, file, size, SV_D2_V1, SV_ISA_SMALL_DSP, 32);
if (r.result == SV_OK)
  r = sv_wait_playing(io, 16000);
```

Keep the input immutable and give the caller exclusive access to the port.
Invalid input returns `SV_BAD_IMAGE` at `SV_VALIDATE` with zero accesses,
leaving current playback alone. A valid image follows the
[bounded recovery protocol](../rtl/README.md#host-recovery). Stop, wait
for halt, upload every word, inspect fault before RUN, then check startup.
On error record result, stage, words and status. Resolve the cause and
reload a known-good file from byte zero with a bounded retry count.
The port has no RAM readback. The host CRC covers the input buffer only.
A transport with a receiver CRC must also compare the received payload
count and checksum before RUN using a staged upload.

## Tests

`make image-test` builds all three files and generates negative fixtures
in `build/images/{game16,game32,d2}/`. These include a wrong generation
with a valid header CRC, wrong ISA and layout, corruption, truncation,
trailing data and a nonzero tail with both CRCs recomputed. Host tests
check rejection before any port access and recovery after upload faults.
`make lm` followed by `make boot-test` exercises SVI1 game reloads after
overflow, timeout, command saturation and PCM starvation on all four RTL
configurations. `make d2-test` checks the raw D2 payload independently.

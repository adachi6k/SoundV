# Moving to the standard SoundV engine

Start new designs with [the scene player](standard.md). D2 was the
experimental engine name. Its generation 4 wire protocol, ELF identifiers,
bank format, command values and CRC coverage remain unchanged. Existing
generation 4 applications can retain their low-level names. This standard build adds
[optional room control](d2-commands.md#room-control). Select it explicitly for
a matching image. The diagnostic scene target retains the earlier timbres and delay.
The new standard mixer produces different PCM with the same score.

| Previous entry | What it selects | New starting point |
| --- | --- | --- |
| `make game-demo`, `make game` | Original game renderer and generation 1 firmware | `make demo`, `make standard-image` |
| `make d2` | Generation 2, single song | `make standard-image` |
| `make d2-preview` | Generation 3 diagnostic preview | `make demo` for the actual score |
| `make d2-preview-scene` | Generation 4 diagnostic sequence | `make demo` |
| `build/images/d2scene.elf` | Generation 4, bank selected at build time | `build/standard/soundv.elf` for the demo |
| `d2_host.h`, `d2_request`, `d2_try_send` | Generation-specific host vocabulary | `soundv.h`, `sv_request`, `sv_try_send` |
| `make example-test` | Original 16 KiB game example | `make standard-example-test` |

The earlier targets remain for compatibility and testing. The standard
build takes its bank and plan from the [demo arranger](standard-demo.md).
The diagnostic matrix can replace intermediate files under `build/images`.
Use the named standard outputs when distributing the demo.

## Rebuild the right components

- The [v0.1.1 IP](https://github.com/adachi6k/SoundV/releases/tag/v0.1.1)
  predates the dual-port Small DSP option. Regenerate the complete IP
  and resynthesize to change CPU or capacity. A previously configured
  dual-port Small DSP with 32 KiB and matching ISA can reload compatible
  firmware through the host without rebuilding the FPGA.
- RAM now defaults to 32 KiB in RTL and C. For a lightweight custom
  16 KiB design set `RAM_KIB=16` and compile with `-DSV_RAM_KIB=16`.
  Select `SMALL_DSP=0` for single-port Small where appropriate.
  Use `soundv_host.h` for raw transport. The standard scene firmware
  requires both Small DSP and 32 KiB.
- The old ER2 board loader accepts at most 16 KiB. Never truncate or
  split a 32 KiB image to fit it. Use a host supporting all 8,192 words.
- Choose a single command header per application. Generation 1
  `game_audio.h` defines complete command words and a different
  `sv_try_send`. Generation 4 `soundv.h` takes structured requests
  with `SV_OP_*` byte opcodes. Replace raw `SV_PLAY` sends with a
  structured `SV_OP_PLAY` request. Rebuild the host. Opcode 2 changes from stop to
  pause and opcode 5 from instrument selection to resume. Do not replay
  old command streams. Check the [command table](d2-commands.md).
- Use the ELF verifier with an independently selected profile, including
  for 32 KiB game images. A raw binary has no generation header. See
  [compatibility and recovery](image.md#compatibility-and-recovery).

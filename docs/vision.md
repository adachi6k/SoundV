# Design vision and progress

[日本語](vision.ja.md) · [Roadmap](roadmap.md) · [README](../README.md)

This experimental project compares programmable and dedicated audio designs. See the [standard firmware guide](standard.md) for the current integration path.

## Research questions

SoundV explores whether a small RISC-V processor can serve as a reusable, programmable audio engine on inexpensive FPGAs. Goma LM executes the synthesis and signal-processing algorithms. The hardware provides memory, host communication and timed PCM output. The goal is to change algorithms without rebuilding the FPGA.

SoundV runs independently of ScreenV. The [music demo](standard-demo.md) illustrates this with a host renderer.

## Progress against the original goals

| Goal | Status and evidence |
| --- | --- |
| Independent RISC-V audio IP | [Goma LM v0.2.1 Small DSP](../rtl/README.md#cpu-options), dual-port 32 KiB shared RAM, host upload, PCM FIFO and single-file RTL. Single-port Small and 16 KiB remain selectable for compatible custom firmware. |
| 48 kHz, signed 16-bit stereo | Verified in RTL simulation; physical output is supplied by the integrator. |
| Standard music engine | Six pitched voices with a modulated lead, four PCM drum samples, four prioritized effect lanes and a delay return. [Scene controls](d2-commands.md) support beat and bar boundaries, layers, fades and jingles. |
| Other firmware | Eight PCM voices and PSG were benchmark workloads. The earlier mixer also evaluated 16 voices. These counts describe those programs. |
| Firmware replacement without FPGA rebuild | Demonstrated with the loader; broader application profiles remain to be demonstrated. |
| ScreenV integration | Playback demonstrated on an earlier Tang Console 138K prototype; current standalone revision has not been independently verified on hardware. |
| Small footprint | [GW1N synthesis](regression.md#gw1n-synthesis) at 27/50 MHz gives 4,046/4,242 LUTs for v0.1.1. Both exceed the 2,000 LUT target. Separate [post-route results](../bench/gowin/README.md) cover a registered test shell on GW5AST-138 Rev C at 27 MHz. |
| Tang Nano 9K standalone | Placement, routing, timing and hardware playback remain unverified. |
| Packed SIMD (RISC-V P) | Small DSP implements five P draft 0.61 operations with shared Zmmul hardware and sticky saturation status. [Streaming measurements](d2.md#indexed-loads-and-scheduling) vary indexed loads and scheduling. They do not isolate the area or speed benefit of P alone. |
| Dedicated RTL comparison | PCM compute-only comparison completed; dedicated RTL wins in this case. Full-system and multifunction comparisons remain open. |
| Reusable audio programming model | Firmware loading and host API exist. A common processing runtime and portable algorithm API remain proposals. |
| Standalone applications | PC audio demos exist; MIDI synth, external retro-computer sound module, input-based effects and MOD/XM player remain candidates. |

See [regression results](regression.md), [area comparison](area-comparison.md), [P and RV32E study](rv32e.md) and [prior art](prior-art.md). The figures above are repository-reported results, not new measurements.

## What would justify using a CPU?

For fixed PCM mixing alone, dedicated RTL is substantially smaller and faster in the existing compute-only experiment. SoundV instead aims to reuse the same execution resources for PCM, FM, procedural sound, sequencing, decoding and effects. Compare equivalent dedicated designs with shared datapaths, equal sample storage, precision, host workload and timing constraints. Measure LUT/FF/DSP/RAM, Fmax, worst-case cycles, underruns, firmware size, reload time and mute interval. Do not claim an area advantage before measuring it.

## Proposed next experiments

- Establish a standalone Tang Nano 9K baseline with an appropriate audio output adapter. Report timing closure, resource usage and sustained playback.
- Benchmark scalar and candidate packed implementations of FIR32/FIR64, stereo gain, biquad EQ, reverb, FFT256, FM and PCM16. Use equal numerical contracts and optimized scalar baselines. Evaluate Zba/Zbb separately, shared versus parallel multipliers, register-port costs and Fmax. P is a draft ISA; partial experiments must not be advertised as full compliance.
- Explore a small audio processing API (init/control/process), separating timing, FIFO and command handling from user algorithms. Test identical firmware on host reference and target where applicable. Faust integration is a research candidate.
- Demonstrate independent applications on the same bitstream with a MIDI synth, a retro-computer sound module and an audio effects processor. The latter requires input transport, buffering, latency and clock-domain handling. MOD/XM playback requires sequencing and sample storage/streaming.
- Compare simpler CPU microarchitectures only if justified by measured real-time headroom and area; preserve the existing LM Small baseline.

These are research directions, not release commitments. The [roadmap](roadmap.md) retains the current development priorities.

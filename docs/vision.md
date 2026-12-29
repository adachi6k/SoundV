# Design vision and progress

[日本語](vision.ja.md) · [Roadmap](roadmap.md) · [README](../README.md)

This experimental project compares programmable and dedicated audio designs. The results below reflect the measured workloads as of 2026-12-29.

## Research questions

SoundV explores whether a small RISC-V processor can serve as a reusable, programmable audio engine on inexpensive FPGAs. Goma LM executes the synthesis and signal-processing algorithms; the hardware provides memory, host communication and timed PCM output. The goal is to change algorithms without rebuilding the FPGA, not merely to change parameters of a fixed sound chip.

ScreenV is one application, not a required dependency. Other applications should demonstrate why programmable audio is useful independently of ScreenV.

## Progress against the original goals

| Goal | Status and evidence |
| --- | --- |
| Independent RISC-V audio IP | Implemented: LM Small RV32I_Zmmul, 16 KiB shared RAM, host loader and PCM FIFO; standalone integration and single-file packaging. |
| 48 kHz, signed 16-bit stereo | Verified in RTL simulation; physical output is supplied by the integrator. |
| PCM, PSG, FM and effects | Basic implementations and game firmware exist. Eight PCM voices measured; 16 voices evaluated in an earlier mixer benchmark, not guaranteed for every firmware. Full ADSR, interpolation, standard compressed formats and external sample streaming remain future work. |
| Firmware replacement without FPGA rebuild | Demonstrated with the loader; broader application profiles remain to be demonstrated. |
| ScreenV integration | Playback demonstrated on an earlier Tang Console 138K prototype; current standalone revision has not been independently verified on hardware. |
| Small footprint | [GW1N synthesis](regression.md#gw1n-synthesis) at 27/50 MHz gives 4,472/4,791 LUTs for v0.1.0 and 4,046/4,242 for main. Both exceed the 2,000 LUT target. Timing remains unverified. |
| Tang Nano 9K standalone | Placement, routing, timing and hardware playback remain unverified. |
| Packed SIMD (RISC-V P) | Draft ISA and candidate instructions studied; implementation and performance/area benefits not measured. |
| Dedicated RTL comparison | PCM compute-only comparison completed; dedicated RTL wins in this case. Full-system and multifunction comparisons remain open. |
| Reusable audio programming model | Firmware loading and host API exist; a common processing runtime and portable algorithm API are proposed, not implemented. |
| Standalone applications | PC audio demos exist; MIDI synth, external retro-computer sound module, input-based effects and MOD/XM player remain candidates. |

See [regression results](regression.md), [area comparison](area-comparison.md), [P and RV32E study](rv32e.md) and [prior art](prior-art.md). The figures above are repository-reported results, not new measurements.

## What would justify using a CPU?

For fixed PCM mixing alone, dedicated RTL is substantially smaller and faster in the existing compute-only experiment. SoundV instead aims to reuse the same execution resources for PCM, FM, procedural sound, sequencing, decoding and effects. Compare equivalent dedicated designs with shared datapaths, equal sample storage, precision, host workload and timing constraints. Measure LUT/FF/DSP/RAM, Fmax, worst-case cycles, underruns, firmware size, reload time and mute interval. Do not claim an area advantage before measuring it.

## Proposed next experiments

- Establish a standalone Tang Nano 9K baseline with an appropriate audio output adapter; report timing closure, resource usage and sustained playback.
- Benchmark scalar and candidate packed implementations of FIR32/FIR64, stereo gain, biquad EQ, reverb, FFT256, FM and PCM16. Use equal numerical contracts and optimized scalar baselines. Evaluate Zba/Zbb separately, shared versus parallel multipliers, register-port costs and Fmax. P is a draft ISA; partial experiments must not be advertised as full compliance.
- Explore a small audio processing API (init/control/process), separating timing, FIFO and command handling from user algorithms. Test identical firmware on host reference and target where applicable; Faust integration is a research candidate.
- Demonstrate independent applications on the same bitstream: MIDI synth, retro-computer sound module and audio effects processor. The latter requires input transport, buffering, latency and clock-domain handling. MOD/XM playback requires sequencing and sample storage/streaming.
- Compare simpler CPU microarchitectures only if justified by measured real-time headroom and area; preserve the existing LM Small baseline.

These are research directions, not release commitments. The [roadmap](roadmap.md) retains the current development priorities.

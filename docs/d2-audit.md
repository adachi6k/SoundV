# Diagnostic timing and PCM regression

For the [standard music demo](standard.md), run `make standard-audit`.
The separate regression below keeps its original synthetic stimuli and
profile identifiers so that revisions can be compared.

With the [usual host and RTL tools](regression.md), run

```sh
make lm
make d2-audit
cat build/d2/audit.json
```

The PR and release regressions run the same check. The RTL CI job publishes
the result separately as `soundv-d2-audit`. The test always uses synthetic
signals from [bank.py](../bench/d2/bank.py), independent of the local
`D2_BANK` and `D2_PLAN` settings. The single-song renderer and the selected
shared-pattern renderer must agree through the start of lap three at
4,118,529 stereo frames. The full 16-bit little-endian PCM digest is pinned
in [the test](../tests/d2_audit.py). The default profile is `scene` (generation 4).
Use `make d2-audit D2_AUDIT_PROFILE=multi` to check generation 3 instead.

For the shorter RTL test the order plays an eight-row intro followed by
two eight-row blocks, then jumps to the second block. Each row lasts 256
frames. The 12,000-frame trace includes both returns at frames 6,144 and
10,240. It starts all four effect lanes, retriggers fire every 240 frames
and sends a warning at frame 6,100. The pinned stress digest covers both
loop boundaries and the effects. Review any digest change with the PCM
and event difference before updating the reference.

- FAST forces consumption whenever data is available. The report excludes
  startup and uses the 11,999 successive output intervals. A run of intervals
  above 562.5 clocks counts consecutive over-budget frames. A single overrun
  need not cause a fault.
- FIFO uses 27 MHz and 48 kHz. Pre-pop occupancy must remain between 1 and
  8 entries. Success requires alternating 562 and 563 clock gaps. The
  existing probe also fails on sticky faults, missing output or PCM mismatch.
- The warning latency runs from the simulated host write to the first
  affected output sample, found by a separate C render with only that
  warning omitted. It includes buffered audio and excludes the receiver.
- For these fixed inputs, even an exact signed 16-bit rail hit fails the
  regression. The deliberate saturation test in `make d2-test` remains separate.

The JSON records the image and PCM digests, FAST statistics, wrap costs,
FIFO minimum and warning latency. Results describe these traces in RTL
simulation. They do not bound every score or include board measurements.

## Preview cross-check

The [preview regression](d2-preview.md) and the audit use the same
[bank and PCM hashes](../tests/fixtures/d2-preview/sha256.json).
Each checks 96,000 frames of both BGM and mixed audio before normalization.
The audit also replays the mixed commands through RTL at 27 MHz and
compares every stereo frame. Listening copies are excluded from the comparison.

## Example results

Local Verilator 5.020 runs with RV32 GCC 13.2.0 and Goma LM v0.2.1
used dual-port Small DSP, 32 KiB and an eight-frame FIFO. The table covers
the 12,000-frame stress trace. Both wraps had the same cost and eight
frames available before consumption.

| Profile | FAST mean | FAST max | Longest over budget (frames) | Cycles per wrap frame | FIFO min | Warning latency (cycles / µs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| multi (3) | 280.195 | 672 | 1 | 625 | 5 | 5,347 / 198.037 |
| scene (4) | 326.607 | 782 | 1 | 733 | 5 | 5,294 / 196.074 |

Compiler versions can change cycle counts. Compare the image hashes and
tool versions in the report before interpreting differences between runs.

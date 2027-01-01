# HDMI capture audio

> These recordings use earlier board builds. For the [standard firmware](standard.md), the IP boundary is signed stereo PCM with a valid strobe. HDMI encoding and capture are downstream.

The user reports recurring audible noise during HDMI capture. We have yet to
locate the source or match the symptom to a specific interval in a recording.
The saved captures also show very little stereo separation. Whether these two
symptoms share a cause is unknown.

## What the recordings show

The [game loader run](game-audio.md) and the Starfall Pass run
have different timelines. The following levels use signed 16-bit sample units.
L−R measures the difference between channels, not the noise floor.

| Recording | Interval | Observation |
|---|---|---|
| Game loader, trimmed | First 3 s | L−R RMS 0.707 versus 3,012.708 in the host reference |
| Game loader, trimmed | 8.5–8.6, 18.0–18.4, 20.2–21.0 s | Channel mean RMS 0.336, 0.339, 0.340 respectively. Absolute peak 1 in each interval |
| Starfall Pass | Full 21 s | L−R standard deviation 0.707. All nine scene changes matched the expected music cues |

For the first three seconds of the loader run, we compared the channel mean
against the C reference in six half-second blocks. In each block we aligned
the middle 480 ms of the reference within ±10 ms of the expected position.
All six best matches were three samples late relative to the trimmed start,
with normalized correlation from 0.99775 to 0.99929. This offset does not
measure end-to-end latency. A high average similarity can hide short clicks.
Quiet gaps do not rule out distortion during playback.

## Repeat the checks

Use Python 3 and NumPy from the repository root. The commands read local
recordings, which are excluded from Git. The first check expects the trimmed
`build/game/live.wav` from the loader test and the corresponding host preview.
The Starfall Pass recording check lives with the ScreenV demo.

```sh
make game-demo
OPENBLAS_NUM_THREADS=1 python3 bench/game/capture_levels.py
```

## Isolate the next occurrence

1. Record the firmware, scene, time of the noise, and whether it also occurs
   on direct HDMI playback. Keep the original uncompressed audio track.
2. Compare the same passage on a direct HDMI receiver and the USB capture
   path. Check a second receiver or capture device if available. Use separate
   left-only and right-only signals to locate any downmix.
3. Compare the affected interval with the host reference, accounting for
   commands and effects. The game intentionally synthesizes noise for percussion.
4. Inspect `status[3]` before the next stop or restart clears it. An underrun
   inserts zero frames, but command overflow and invalid accesses also set
   this flag. Compare the PCM stream before HDMI encoding with decoded HDMI
   samples to narrow down where the first difference appears.

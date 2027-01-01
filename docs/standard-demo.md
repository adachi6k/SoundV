# Listen to SoundV on a PC

The [video](audio/demo.mp4) and [audio](audio/demo.mp3) play the same
21-second sequence. Both use the [C reference mixer](../src/d2.c).
No board, external RTL or cross compiler is required to hear the demo.
Start with your volume low.

From a checkout on little-endian Ubuntu 24.04 run

```sh
sudo apt-get install -y build-essential python3
make demo
```

Open `build/standard/mix.wav` for the scene sequence with effects or
`bgm.wav` in that directory for the same sequence without effect commands.
The corresponding `.raw` files are interleaved signed 16-bit little-endian
stereo PCM at 48 kHz. Each contains 1,008,000 frames with no normalization.
The renderer checks the length and rejects either signed rail.

## What to listen for

| Time (s) | What changes |
| ---: | --- |
| 0 | Skyline Ridge starts at 160 BPM. |
| 2.7 | Underground reflections turn on for the music and effects. |
| 3.0 / 4.5 | A descending strike and a rising sweep play over the score. |
| 6.0–6.2 | Hit, warning, fire and drone requests arrive in quick succession. |
| 7.125 | A beat-synchronized layer change leaves the lead, bass and drums. |
| 8.9 | The room returns to outdoors. |
| 9.0 | All layers are enabled again. Notes enter on their next trigger. |
| 9.6 | A boss explosion starts with a bright noise burst and a falling pitch. |
| 12.0 | The town cue takes over on a bar boundary at 100 BPM. |
| 14.4–15.9 | A one-bar jingle interrupts the town cue, then playback resumes. |
| 17.1 | A chime sounds over the town cue. |
| 18.8 | A 1.5-second music fade begins. |
| 20.3 / 20.4 | Music stops. The last effect plays by itself. |

The host requests the layer changes at 7.1 and 8.7 seconds, the town
scene at 11.2 and the jingle at 14.1. The audio engine applies them on
its own beat or bar clock. `events.txt` lists the request frame and
32-bit command. These are audio frame numbers, independent of video rate.

## Recreate the bank

`make demo-bank` generates `source.bank`, `plan.json`, `packed.bank`
and `events.txt` in `build/standard/`. The [arranger](../bench/standard/arrange.py)
reads the existing [game bank](../bench/game/bank.c), including the
[original Skyline Ridge score](../bench/ridge/score.py). The source bank
and plan are inputs to the [shared pattern packer](../bench/multi.py).
The host renderer reads the packed bank. Firmware embeds the same 25,624
bytes in the 32 KiB image. Do not upload a bank alone as firmware.

| ID | Arrangement | Frames per row | Length before loop or return |
| ---: | --- | ---: | ---: |
| 0 | Skyline Ridge / 蒼天の稜線, bars 1–8, 25–32 and 57–64 | 4,500 | 1,728,000 frames (36 s) |
| 1 | Town, all four bars | 7,200 | 460,800 frames (9.6 s) |
| 2 | Jingle, reuses bar 64 of Skyline Ridge | 4,500 | 72,000 frames (1.5 s) |

The original 64-bar score and town cue exceed the shared dictionary
capacity. This 24-bar arrangement keeps the introduction, refrain and
ending. With the town loop and jingle it uses 56 of 58 distinct eight-row
patterns and 58 of 256 order entries. The jingle shares its two patterns
with the ending. The packer rejects scores that exceed either limit.

The six pitched parts are lead, answer, bass, arpeggio and the two outer
chord tones. The bass carries the root. All six parts use phase modulation.
The six stereo tables reuse the original wave shapes with fixed panning.
The kick and snare use linear interpolation from 6 to 24 kHz. The hat and
crash use two rendered noise tails. The scene player uses its own effect
patches. The original falling sword, rising cue and low hit are represented
by fire (1), missile (5) and hurt (7). The warning (20), drone (8), boss (9) and
chime (17) demonstrate additional patches. The old lead instrument swap
has been replaced by layer changes.

## Recreate the monitor and listening copies

```sh
sudo apt-get install -y python3-numpy python3-pil fonts-dejavu-core ffmpeg
make demo-media
```

Find `demo.mp4`, `demo.mp3` and `monitor.png` under `build/standard/`.
Use an FFmpeg build with libx264, AAC and libmp3lame. Set `FFMPEG` to
an alternate executable path if needed.

When replacing the demo, attach the newly generated MP4 to the SoundV
issue on GitHub. Put its bare GitHub attachment URL on a separate line
in both READMEs so GitHub displays a player. Keep the repository MP4 and
MP3 links for other Markdown viewers. Verify that both previews play the
same clip and show the room changes.

The [monitor](../bench/standard/monitor.c) samples the mixer state once
per 1,600 frames. A byte comparison against the normal render checks that
tracing leaves the audio unchanged. The [visualizer](../bench/standard/monitor.py)
shows the selected room, current cue, row within the bar, six pitch registers with
an envelope threshold, drum cursors and active effect lanes. The left
and right meters use the actual peaks over each video frame. Very short
events can fall between snapshots. Compressed copies are for listening.
Use the raw PCM for comparison.

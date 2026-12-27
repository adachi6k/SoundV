"""Skyline Ridge / 蒼天の稜線. An original 64-bar SoundV score, E minor, 160 bpm."""
import math
import random
import sys
from pathlib import Path

# Each slot is a sixteenth; a number after a dot specifies duration in slots.
# Harmonic minor leading tones and chromatic passing notes are explicit.
names = 'C C# D D# E F F# G G# A A# B'.split()


def key(note):
    return 0 if note == '_' else names.index(note[:-1]) + 12 * (int(note[-1]) + 1)


def part(line):
    out = []
    for token in line.split():
        note, _, length = token.partition('.')
        out += [key(note)] + [255] * (int(length or 1)-1)
    assert len(out) == 16, (line, len(out))
    return out


# Bass and upper string voicings. Keep common tones through changes.
voicing = {
    'e': 'E2 G3 B3 E4', 'c': 'C2 G3 C4 E4', 'd': 'D2 A3 D4 F#4',
    'g': 'G2 G3 B3 D4', 'a': 'A1 A3 C4 E4', 'b': 'B1 F#3 B3 D#4',
    'f': 'F#2 A3 C4 F#4', 'h': 'B1 G3 B3 D4', 'x': 'D2 A3 C4 F#4',
    's': 'B1 F#3 B3 E4', 'm': 'B1 F#3 B3 D4', 'z': 'G2 G3 C4 E4',
    'j': 'F#2 A3 D4 F#4', 'v': 'C2 B3 E4 G4', 'u': 'A1 G3 C4 E4',
    'r': 'D2 B3 D4 G4', 't': 'C2 G3 C4 D4',
}
chords = [list(map(key, line.split())) for line in voicing.values()]
bars = []


def bar(harmony, lead, style='drive', second=None, fill=False):
    bars.append((harmony, lead, style, second, fill))


# 1-4  Signal over a pedal, answered by the rhythm section.
bar('e', '_.4 B4.2 E5.3 F#5 G5.2 B5.4', 'call')
bar('c', 'G5.6 E5.2 D5.3 B4 C5.2 D5.2', 'call')
bar('a d', 'E5.3 C5 A4.2 B4.2 D5.3 A4 F#4.2 A4.2', 'rise')
bar('s b', 'B4.4 E5.4 D#5.3 B4 F#4 A4 B4 D#5', 'rise', fill=True)

# 5-16  The ascent. A displaced three-note accent over eighth-note bass.
bar('e', 'E5.3 B4 G4.2 B4 E5 _.2 F#5.2 G5.2 B5.2')
bar('c', 'A5.3 G5 E5.4 _.2 D5 E5 G5.2 E5.2')
bar('g j', 'D5.3 G4 B4.2 D5.2 F#5.3 E5 D5.2 A4.2')
bar('h b', 'B4.6 _.2 F#4.2 A4 B4 D#5.2 F#5.2', fill=True)
bar('e', 'E5.3 B4 G4.2 B4 E5 _.2 G5.2 B5.2 E6.2')
bar('v', 'D6.3 B5 G5.4 _.2 E5 G5 B5.2 G5.2')
bar('a', 'C6.2 B5.2 A5.3 E5 G5.2 E5.2 C5.2 A4.2')
bar('d x', 'F#5.6 E5.2 D5.2 A4 D5 F#5 A5 G5 F#5', fill=True)
bar('g', 'G5.4 D5.2 B4.2 D5.3 G5 B5.2 A5.2', 'open')
bar('j h', 'F#5.4 D5.2 A4.2 B4.3 D5 G5.2 F#5.2', 'open')
bar('c a', 'E5.3 G5 E5.2 C5.2 A4.3 C5 E5.2 G5.2', 'open')
bar('s b', 'F#5.4 E5.4 D#5.2 B4.2 A4 B4 C5 D#5', 'drive', fill=True)

# 17-24  Climbing sequences, then a stop before the refrain.
bar('c', 'E5.6 G5.2 B5.4 G5.2 E5.2', 'rise', 'C5.6 E5.2 G5.4 E5.2 C5.2')
bar('d', 'F#5.6 A5.2 C6.4 A5.2 F#5.2', 'rise', 'D5.6 F#5.2 A5.4 F#5.2 D5.2')
bar('h', 'G5.3 A5 B5.4 D6.4 B5.4', 'rise', 'D5.3 E5 G5.4 B5.4 G5.4')
bar('e', 'E6.6 D6.2 B5.3 G5 E5.2 G5.2', 'rise', fill=True)
bar('a', 'A5.3 B5 C6.4 E6.4 C6.4', 'open')
bar('g j', 'B5.3 G5 D5.4 A5.3 F#5 D5.4', 'open')
bar('f s', 'C5.2 E5.2 F#5.2 A5.2 B5.4 E6.4', 'rise')
bar('b', 'D#6.6 B5.2 _.4 B4 D#5 F#5 A5', 'break', fill=True)

# 25-40  Refrain. Contrary motion in the response and a different cadence.
hook = [
    ('e', 'B5.5 G5 A5 B5 E6.4 D6.2 B5.2', 'G5.5 E5 F#5 G5 B5.4 A5.2 G5.2'),
    ('c', 'C6.3 B5 G5.2 E5.2 G5.6 E5.2', 'E5.3 G5 E5.2 C5.2 E5.6 C5.2'),
    ('g', 'D5.2 B4.2 D5.3 G5 B5.4 A5.2 G5.2', 'B4.2 G4.2 B4.3 D5 G5.4 F#5.2 E5.2'),
    ('d', 'A5.7 F#5 D5.2 F#5.2 A5 B5 A5 F#5', 'F#5.7 D5 A4.2 D5.2 F#5 G5 F#5 D5'),
    ('a', 'E5.3 A5 C6.2 B5.2 A5.4 E6.4', 'C5.3 E5 A5.2 G5.2 E5.4 C6.4'),
    ('e h', 'D6.2 B5.4 G5.2 B5.3 A5 G5.2 E5.2', 'B5.2 G5.4 E5.2 G5.3 F#5 E5.2 B4.2'),
    ('c d', 'G5.3 E5 C5.2 G4.2 A4.2 D5.2 F#5.2 A5.2', 'E5.3 C5 G4.2 E4.2 F#4.2 A4.2 D5.2 F#5.2'),
    ('s b', 'B5.6 E6.2 D#6.4 F#5 A5 B5 D#6', 'F#5.6 B5.2 B5.4 D#5 F#5 G5 B5'),
]
for h, melody, harmony in hook:
    bar(h, melody, 'open', harmony, h in ('d', 's b'))
for h, melody, harmony in hook[:4]:
    bar(h, melody, 'open', harmony)
bar('z', 'C6.4 G5.2 E5.2 C5.2 E5.2 G5.2 B5.2', 'open', 'G5.4 E5.2 C5.2 G4.2 C5.2 E5.2 G5.2')
bar('d', 'A5.3 B5 D6.3 C6 A5.2 F#5.2 E5.2 D5.2', 'open', 'F#5.3 G5 A5.3 G5 F#5.2 D5.2 C5.2 A4.2')
bar('h b', 'G5.4 B5.2 D6.2 D#6.4 F#6.4', 'rise', 'D5.4 G5.2 B5.2 B5.4 A5.4')
bar('e', 'E6.10 _.2 B4 G4 F#4 E4', 'break', 'B5.10 _.6', True)

# 41-48  Half-time interlude, bass and falling bells.
for h, melody in [
    ('v','B4.8 G4.4 E4.4'), ('r','A4.6 G4.2 D4.6 B3.2'),
    ('u','C4.4 E4.4 A4.4 B4.4'), ('h','G4.10 D4.2 G4.2 B4.2'),
    ('c','C5.6 B4.2 G4.4 E4.4'), ('d','D5.6 C5.2 A4.4 F#4.4'),
    ('s','B4.4 E5.4 F#5.4 A5.4'), ('b','D#5.4 F#5.4 B5.4 A5 G5 F#5 D#5')]:
    bar(h, melody, 'quiet' if len(bars)<46 else 'rise', fill=h=='b')

# 49-56  Solo with alternating pedal notes.
for h, melody in [
    ('e','E5 G5 B5 G5 E6 B5 G5 B5 F#6.3 E6 D6 B5 G5 E5'),
    ('d','F#5 A5 D6 A5 E6 A5 F#6 A5 D6.4 A5.2 F#5.2'),
    ('c','G5 E5 C5 E5 B5 E5 C6 E5 D6 E6 D6 B5 G5 E5 D5 C5'),
    ('h b','B4.2 D5.2 G5.2 B5.2 F#5 A5 B5 D#6 F#6.2 D#6.2'),
    ('a','E6 C6 A5 E5 C5 E5 A5 C6 E6.3 D6 C6 B5 A5 G5'),
    ('g','B5 G5 D5 G5 B5 D6 B5 G5 F#5.2 G5.2 A5.2 B5.2'),
    ('f','C6 A5 F#5 C5 F#5 A5 C6 E6 F#6.3 E6 C6 A5 F#5 E5'),
    ('b','D#5.2 F#5.2 A5.2 B5.2 D#6.4 _.2 F#5 A5')]:
    bar(h, melody, 'drive', fill=h=='b')
for h, melody, harmony in hook[:6]:
    bar(h, melody, 'final', harmony)
bar('c b','C6.3 B5 G5.2 E5.2 F#5 A5 B5 D#6 F#6.2 D#6.2', 'final',
    'E5.3 G5 E5.2 C5.2 D#5 F#5 G5 B5 A5.2 B5.2', True)
bar('e','E6.12 _.4', 'end', 'B5.12 _.4')


def arrange():
    assert len(bars) == 64
    rows = []
    for i, (h, lead, style, second, fill) in enumerate(bars):
        a, b = part(lead), part(second or '_.16')
        quiet = style in ('quiet', 'call')
        for j in range(16):
            chord = list(voicing).index(h.split()[0 if j < 8 else -1])
            root, *triad = chords[chord]
            bass = root if j%2 == 0 else 255
            if quiet:
                bass = root if j in (0, 8) else 255
            elif j in (6, 14):
                bass += 12 if i%2 else 7
            elif j in (3, 11) and style in ('drive','final'):
                bass = root
            if j == 15 and i%2 and not quiet:
                bass = root+7
            # The high bit of the chord requests a rhythm guitar attack.
            stab = j in {'call':[0,6,10], 'quiet':[], 'drive':[0,2,3,6,8,10,11,14],
                         'open':[0,6,8,12], 'rise':[0,2,4,6,8,10,12,14],
                         'break':[0,6], 'final':[0,3,6,8,11,14], 'end':[0]}[style]
            if j == 8 and len(h.split()) == 2 and not quiet:
                stab = True
            arp = triad[[0,1,2,1,0,2,1,2][j%8]] + (12 if quiet or style=='rise' else 0)
            if style in ('drive','open','end') and j%2:
                arp = 255
            if style == 'drive' and i>=48:
                arp = 0
            kick = j in (0,6,8,11,14)
            snare = j in (4,12)
            if quiet:
                kick, snare = j in (0, 10), j == 8 and style=='quiet'
            elif style=='rise':
                kick = j%4 == 0 or j==14
            elif style=='final':
                kick = j%2 == 0 or j in (3,11)
            if fill and j>=10:
                kick, snare = j in (10,14), j in (10,11,12,14,15)
            hat = j%2==0 and (not quiet or j%4==2)
            crash = j==0 and (i%4==0 or i in (16,22,30,38,39,46,55,62,63))
            if style=='end':
                stab = kick = snare = j==0
                bass = root if not j else (0 if j==12 else 255)
                arp, hat = 0, False
            drums = kick + 2*snare + 4*hat + 8*crash
            flags = 16*quiet + 32*(style in ('open','final','end')) + 64*(style=='end')
            rows.append([a[j], b[j], bass, chord+128*stab, arp, drums+flags])
    assert len(rows)==1024
    return rows


def main(out):
    rows = arrange()
    rng = random.Random(27183)
    tau = math.tau
    sin = math.sin
    def table(fn):
        v = [fn(tau*x/256) for x in range(256)]
        mean = sum(v)/len(v)
        peak = max(abs(x-mean) for x in v)
        return [round(126*(x-mean)/peak) for x in v]

    # Single-cycle timbres. Harmonic limits differ by intended register.
    sine = table(sin)
    brass = table(lambda x: sum(sin(k*x)/k**.94 for k in range(1,9)))
    string = table(lambda x: sum(sin(k*x+.22*k*k)/k**.92 for k in range(1,15)))
    bass = table(lambda x: math.tanh(1.6*sin(x)+.63*sin(2*x)+.38*sin(3*x)+.16*sin(6*x)))
    guitar = table(lambda x: math.tanh(2.6*sin(x+.7*sin(2*x))+.9*sin(3*x)+
                                         .6*sin(4*x)+.41*sin(7*x)+.25*sin(11*x)))
    kick, snare = [], []
    previous = 0
    for i in range(768):
        t = i/6000
        decay = 1-i/768
        p = tau*(50*t+1.52*(1-math.exp(-115*t)))
        kick.append(round(125*math.tanh(1.55*sin(p)+.4*sin(2*p))*decay**1.55))
        n = rng.uniform(-1,1)
        shell = sin(tau*(178*t+.28*(1-math.exp(-120*t))))
        snare.append(round(118*math.tanh(.92*(n-.42*previous)+
                         shell*math.exp(-19*t)+.34*sin(tau*336*t))*decay**1.65))
        previous = n
    pitch = [0]+[round(2**32 * 440 * 2**((n-69)/12) / 48000) for n in range(1,96)]
    assert all(0<=n<96 or n==255 for row in rows for n in (row[0],row[1],row[2],row[4]))
    with (out/'song.h').open('w') as f:
        print('#include <stdint.h>',file=f)
        for name,data in [('sine',sine),('brass',brass),('strings',string),
                          ('basswave',bass),('guitar',guitar),('kick',kick),('snare',snare),
                          ('pitch',pitch)]:
            kind = 'uint32_t' if name=='pitch' else 'int8_t'
            print(f'static const {kind} {name}[] = {{'+','.join(map(str,data))+'};', file=f)
        for name, data in [('chords',chords),('song',rows)]:
            print(f'static const uint8_t {name}[][{len(data[0])}] = {{',file=f)
            for row in data:
                print('{'+','.join(map(str,row))+'},',file=f)
            print('};',file=f)


if __name__ == '__main__':
    main(Path(sys.argv[1]))

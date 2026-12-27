"""SoundV reductions. Each pair is a bar, high voice then low voice.
Numbers are MIDI pitches, 0 is rest, -1 continues the previous note.
"""
from pathlib import Path
import math
import random
import sys

# Pezold, Menuet, B.W. XLIII(2), 1894, p.26. Opening strain in eighths.
minuet = [
    ([74,-1,67,69,71,72], [55,-1,-1,-1,59,-1]),
    ([74,-1,67,-1,67,-1], [59,-1,-1,-1,-1,-1]),
    ([76,-1,72,74,76,78], [60,-1,-1,-1,-1,-1]),
    ([79,-1,67,-1,67,-1], [59,-1,-1,-1,-1,-1]),
    ([72,-1,74,72,71,69], [57,-1,-1,-1,-1,-1]),
    ([71,-1,72,71,69,67], [55,-1,-1,-1,-1,-1]),
    ([66,-1,67,69,71,67], [62,-1,59,-1,55,-1]),
    ([69,-1,-1,-1,-1,-1], [62,-1,50,60,59,57]),
    ([74,-1,67,69,71,72], [59,-1,-1,-1,55,-1]),
    ([74,-1,67,-1,67,-1], [54,-1,57,-1,54,-1]),
    ([76,-1,72,74,76,78], [52,-1,-1,-1,-1,-1]),
    ([79,-1,67,-1,67,-1], [57,-1,60,59,57,55]),
    ([72,-1,74,72,71,69], [54,-1,-1,-1,50,-1]),
    ([71,-1,72,71,69,67], [55,-1,-1,-1,59,-1]),
    ([69,-1,71,69,67,66], [60,-1,62,-1,50,-1]),
    ([67,-1,-1,-1,-1,-1], [55,-1,-1,-1,-1,-1]),
]

# Joplin, Maple Leaf Rag, John Stark, copyright 1899, p.3.
# Sixteenths. Octaves folded and inner parts reduced to a countermelody.
a = [0,68,75,68,72,75,-1,68]
b = [75,67,70,75,-1,-1,0,0]
rag = [
    a, b, a, [75,67,70,75,-1,-1,0,75],
    [0,68,73,78,0,77,0,77], [0,68,73,78,0,77,0,0],
    [0,41,46,53,0,53,58,65], [0,65,70,77,0,77,82,89],
    [80,-1,80,-1,80,-1,80,80], [-1,85,87,82,85,87,-1,80],
    [-1,82,83,80,82,84,-1,80], [85,80,82,-1,80,-1,0,80],
    [-1,-1,80,-1,80,-1,80,80], [-1,75,77,72,75,77,-1,68],
    [-1,70,71,68,70,72,-1,68], [68,65,68,-1,65,-1,0,0],
]
# Bass, offbeat dyad and answering FM voice. Flattened notes in A-flat.
chords = {
    'A': (44, 60, 63, 63), 'E': (39, 58, 61, 67),
    'D': (37, 56, 61, 65), 'M': (37, 56, 61, 64),
    'B': (34, 56, 62, 65),
    'X': (0, 0, 0, 0),
}
harmony = 'AA EE AA EE MD MD XX XX BB DD ME DD BB AA ME AA'.split()


def expand(notes):
    return [x for n in notes for x in (n, -1)]


def main(out):
    events = []
    for high, low in minuet:
        assert len(high) == len(low) == 6
        events.extend((x, y, 0, 0, 0, 0) for x,y in zip(expand(high), expand(low)))
    silence = [(0,)*6]*8
    events.extend(silence)
    assert len(rag) == len(harmony) == 16
    for i, bar in enumerate(rag):
        assert len(bar) == 8
        for j, note in enumerate(bar):
            bass, third, fifth, answer = chords[harmony[i][j//4]]
            if i in (6, 7):
                events.append((note, 29 if i == 6 and j == 0 else 0, 0, 0, 0, 0))
                continue
            if j == 0 and i in (1, 3):
                bass = 39
            if j == 4 and i in (0, 2):
                bass = 43
            if j % 4 == 0:
                events.append((note, answer, bass, 0, 0, 1 if j == 0 else 2))
            elif j % 4 == 2:
                events.append((note, 0, 0, third, fifth, 3))
            else:
                events.append((note, -1, -1, -1, -1, 0))
    events.extend(silence)
    assert len(events) == 336
    assert all(n in (-1, 0) or 24 <= n < 96 for event in events for n in event[:5])
    # Store each row in six bytes. The next row tells the envelope when to release.
    steps = [round(2**32 * 440 * 2**((i-69)/12) / 48000) if i else 0 for i in range(96)]
    sine = [round(127*math.sin(i*math.tau/256)) for i in range(256)]
    rng = random.Random(39)
    drum = []
    for i in range(256):
        t = i/4000
        kick = math.sin(math.tau*(59*t + 1.25*(1-math.exp(-90*t))))
        snap = .52*math.sin(math.tau*183*t) + .48*rng.uniform(-1,1)
        drum.append(round(120*kick*(1-i/256)**2))
        drum.append(round(110*snap*(1-i/256)**3))
    with (out/'score.h').open('w') as f:
        print('#include <stdint.h>', file=f)
        for kind, name, data in [('uint32_t','pitch',steps),('int8_t','waveform',sine),
                                 ('int8_t','drum',drum)]:
            print(f'static const {kind} {name}[] = {{'+','.join(map(str,data))+'};', file=f)
        print('static const int8_t events[][6] = {',file=f)
        for row in events:
            print('{'+','.join(map(str,row))+'},',file=f)
        print('};',file=f)
    keys = [0]*5
    with (out/'keys.hex').open('w') as f:
        for row in events:
            keys = [k if n < 0 else n for k,n in zip(keys,row)]
            mask = sum(1 << (n-24) for n in set(keys) if n)
            print(f'{mask:018x}',file=f)
        print('0\n'*(512-len(events)),end='',file=f)


if __name__ == '__main__':
    main(Path(sys.argv[1]))

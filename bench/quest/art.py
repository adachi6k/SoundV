"""SCREEN 8 pixel art for Starfall Pass. One RLE stream per VRAM upload."""
import itertools
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hdmi"))
from font import font


def box(x, y, w, h, c):
    x1, x2 = max(x, 0), min(x+w, 256)
    if x1 < x2:
        for j in range(max(y, 0), min(y+h, len(img))):
            img[j][x1:x2] = bytes([c]) * (x2-x1)


def text(x, y, s, color):
    for glyph in s:
        for i, col in enumerate(bytes.fromhex(font.get(glyph, ""))):
            for j in range(7):
                if col & (1 << j):
                    box(x+i, y+j, 1, 1, color)
        x += 6


def emit(name):
    stream = []
    for c, run in itertools.groupby(b"".join(img)):
        n = len(list(run))
        while n:
            stream.extend([min(255, n), c])
            n -= min(255, n)
    print("static const unsigned char", name, "[] = {")
    for i in range(0, len(stream), 32):
        print(",".join(map(str, stream[i:i+32]))+",")
    print("};")


for town in (0, 1):
    rng = random.Random(728+town)
    img = [bytearray(256) for _ in range(212)]
    sky = [6, 38, 39, 71, 103, 135, 167, 199] if not town else [42, 78, 110, 114, 150, 182, 218, 254]
    for i, c in enumerate(sky):
        box(0, 20+12*i, 256, 12, c)
    for i in range(56):
        x, y = rng.randrange(256), rng.randrange(22, 77)
        box(x, y, 1, 1, 255)
        if i % 11 == 0:
            box(x-1,y,3,1,223)
            box(x,y-1,1,3,255)
    for y in range(-19, 20):
        v = int((380-y*y)**.5)
        box(183-v, 57+y, 1+2*v, 1, 254 if town else 255)
    for _ in range(15):
        x,y = rng.randrange(256), rng.randrange(55,91)
        box(x,y,rng.randrange(12,47),2,222 if town else 139)
    for x0,h in [(16,46),(60,68),(112,44),(155,26),(239,59)]:
        for y in range(h):
            w = y + y//3 + rng.randrange(3)
            box(x0-w,123-h+y,w*2,1,74 if town else 42)
            box(x0-w,123-h+y,w+y//5,1, 182 if y<12 else 110 if town else 70)
            if y<9:
                box(x0-w,123-h+y,w,1,255)
    for x in range(0,256,2):
        h = rng.randrange(9)
        box(x,112-h,2,h+14,37)
    for y in range(122,154):
        box(0,y,256,1,134 if town else 70)
        w = rng.randrange(3,27)
        box(183-w//2,y,w,1,253 if town else 203)
    for x in range(0,256,7):
        box(x,136+rng.randrange(15),6,1,171)
    for x in ([12,44,74,115,159,213,240] if town else [31,42,54,65]):
        y = rng.randrange(88,111) if town else rng.randrange(69,94)
        w = 11 if town else 5
        box(x-w,y,w*2,123-y,42 if town else 37)
        box(x-w,y,4,123-y,74)
        for i in range(w+6):
            box(x-i,y-w-6+i,2*i,1,49 if town else 5)
        for j in range(y+8,119,9):
            box(x-2,j,3,5,253)
    for x in [3,14,226,240,252]:
        h = rng.randrange(32,64)
        for i in range(h):
            w = i//6+i%10//3
            box(x-w,160-h+i,2*w+1,1,33)
    box(0,155,256,32,5)
    box(0,155,256,2,203 if not town else 253)
    for y in range(158,184,7):
        for x in range(-10,256,18):
            box(x+(y%2)*9,y,17,6,rng.choice([37,38,41,42]))
    box(0,0,256,20,5)
    box(0,186,256,26,5)
    text(8,7,"LANTERN BAY" if town else "STARFALL PASS",255)
    text(154,7,"SHARDS",203)
    text(11,195,"A D MOVE   J SLASH   K JUMP   T GATE",223)
    emit("bay" if town else "pass")
img = [bytearray(256) for _ in range(44)]
hero = [
"      aa    a","    aaffaaaa","   affffffaa","  afffffffaa"," aafffffafaa","  aaffaaaaaa",
"  aawwwawwa","   awwewwea","    awwwwa","  rrrrrrrrr","rrrrraabbaa","rr  abbfbbaw",
"   wabfffba","    aabbbaa","   aagggggaa","  aaabaaba aa","    abb abba","    aaa  aaa",
"   affa  affa","   aaaa  aaaa"]
for j,row in enumerate(hero):
    for i,k in enumerate(row):
        if k!=" ":
            for flip in (0,1):
                box(32*flip+2*(13-i if flip else i),2*j,2,2,
                    dict(a=5,f=254,w=218,e=5,r=61,b=107,g=29)[k])
for j in range(-9,10):
    w = (10-abs(j))*2//3
    box(72-w,j+10,2*w+1,1,255)
    box(72-w+1,j+10,w,1,235)
    box(73,j+10,w,1,139)
for j in range(28):
    w= int((784-j*j)**.5)
    box(88+w, j+2, 6,1,255)
    box(85+w, j+2, 3,1,235)
    box(164-w,j+2,6,1,255)
    box(170-w,j+2,3,1,235)
text(180,4,"CLEAR",254)
emit("sprites")

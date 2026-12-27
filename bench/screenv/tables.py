"""Generate one cycle of test data and a short adaptive delta stream."""
import math


def table(name, typename, values):
    print(f"static const {typename} {name}[] = {{")
    for start in range(0, len(values), 12):
        print("  " + ", ".join(map(str, values[start:start + 12])) + ",")
    print("};")


wave = [round(32767 * math.sin(math.tau * i / 256)) for i in range(256)]
table("sine", "int16_t", wave)
pred, step = 0, 32
packed = []
for i in range(256):
    delta = wave[3*i % 256] // 2 - pred
    mag = min(7, abs(delta) // step)
    code = mag | (8 if delta < 0 else 0)
    pred += (-1 if delta < 0 else 1) * (2*mag+1) * step // 2
    step = max(8, min(2048, step * (12+mag*2) // 16))
    if i % 2:
        packed.append(low | code << 4)
    else:
        low = code
table("codes", "uint8_t", packed)

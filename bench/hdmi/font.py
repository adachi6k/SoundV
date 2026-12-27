# Five columns per glyph, top pixel in bit zero.
font = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+",
                """7e1111117e 7f49494936 3e41414122 7f4141221c 7f49494941
                7f09090901 3e41495172 7f0808087f 00417f4100 2040413f01
                7f08142241 7f40404040 7f020c027f 7f0408107f 3e4141413e
                7f09090906 3e4151215e 7f09192946 2649494932 01017f0101
                3f4040403f 1f2040201f 7f2018207f 6314081463 0304780403
                6151494543 3e4549513e 00427f4000 4261514946 2241494936
                1814127f10 2745454539 3c4a494930 0171090503 3649494936
                064949291e 08083e0808""".split(), strict=True))
pixels = ["0"] * 32768


def label(x, y, text, width=1):
    for char in text:
        for col in bytes.fromhex(font.get(char, "0000000000")):
            for bit in range(7):
                start = (y + bit) * 256 + x
                if col & (1 << bit):
                    pixels[start:start + width] = ["1"] * width
            x += width
        x += 2

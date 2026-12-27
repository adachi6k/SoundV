from pathlib import Path


def mux(file, base, width, name, addr):
    values = [int(x, base) for x in Path(file).read_text().split()]
    depth = len(values).bit_length() - 1
    assert len(values) == 2**depth
    a = name + '_addr'
    lines = [f'wire [{depth-1}:0] {a} = {addr};', f'wire [{width-1}:0] {name};']
    cache = {0: "1'b0", 65535: "1'b1"}
    for bit in range(width):
        prev = []
        for i in range(0, len(values), 16):
            n = sum(((x >> bit) & 1) << j for j,x in enumerate(values[i:i+16]))
            if n not in cache:
                q = f'{name}_{n:04x}'
                cache[n] = q
                lines.append(f"wire {q}; LUT4 #(.INIT(16'h{n:04x})) l_{q} ({q},{a}[0],{a}[1],{a}[2],{a}[3]);")
            prev.append(cache[n])
        for k in range(4, depth):
            prev = [f'({a}[{k}] ? {prev[i+1]} : {prev[i]})' if prev[i]!=prev[i+1] else prev[i] for i in range(0,len(prev),2)]
        lines.append(f'assign {name}[{bit}] = '+prev[0].replace(' ? ',' ?\n')+';')
    return '\n'.join(lines)

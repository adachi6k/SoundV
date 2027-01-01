"""Check the physical RAM lanes of the GW1N SoundV netlist."""

import json
import sys
from pathlib import Path

dual = sys.argv[1] == "1"
kib = int(sys.argv[2])
area = Path(sys.argv[3])
depth = kib * 256
width = 16384 // depth
addr_bits = depth.bit_length() - 1
skip = 14 - addr_bits
kind = "DPB" if dual else "SP"
module = json.loads((area / "sound.json").read_text())["modules"]["soundv"]
cells = module["cells"].values()
blocks = [cell for cell in cells if cell["type"] == kind]
read = module["netnames"]["ram_data"]["bits"]
assert len(blocks) == 32 // width and len(read) == len(set(read)) == 32
consumed = {
    bit
    for cell in cells
    for port, bits in cell["connections"].items()
    if cell["port_directions"][port] == "input"
    for bit in bits
}
for port in module["ports"].values():
    if port["direction"] == "output":
        consumed.update(port["bits"])

if dual:
    fetch = module["netnames"]["gen_small_dsp.dsp.cpu.if_rdata"]["bits"]
    assert len(fetch) == len(set(fetch)) == 32
    assert set(fetch).isdisjoint(read)
    fetch_addresses = set()
    ground = next(c["connections"]["G"][0] for c in cells if c["type"] == "GND")

lanes = {}
inputs = set()
addresses = set()
for block in blocks:
    pins = block["connections"]
    if dual:
        assert all(int(block["parameters"]["BIT_WIDTH_" + i], 2) == width for i in "01")
        data, code = ("A", "B") if pins["DOA"][0] in read else ("B", "A")
        assert pins["WRE" + code] == [ground]
        fetch_addresses.add(tuple(pins["AD" + code][skip:]))
        instruction = pins["DO" + code]
        pins = {k: pins[k + data] for k in ("DO", "DI", "WRE", "AD")}
    else:
        assert int(block["parameters"]["BIT_WIDTH"], 2) == width
    offset = read.index(pins["DO"][0])
    assert offset % width == 0 and offset not in lanes
    assert pins["DO"][:width] == read[offset : offset + width]
    assert consumed.isdisjoint(pins["DO"][width:])
    if dual:
        assert instruction[:width] == fetch[offset : offset + width]
        assert consumed.isdisjoint(instruction[width:])
    assert all(isinstance(bit, int) for bit in pins["DI"][:width])
    inputs.update(pins["DI"][:width])
    addresses.add(tuple(pins["AD"][skip:]))
    lanes[offset] = pins["WRE"][0]

assert len(inputs) == 32 and len(addresses) == 1
if dual:
    assert len(fetch_addresses) == 1 and fetch_addresses != addresses
    assert len(set(fetch_addresses.pop())) == addr_bits
assert len(set(addresses.pop())) == addr_bits
assert len(set(lanes.values())) == 4
for offset in range(0, 32, 8):
    assert all(lanes[i] == lanes[offset] for i in range(offset, offset + 8, width))
print(f"PASS {len(blocks)} x {depth}x{width} {kind}, 4 byte enables, shared address per port")

"""Check the physical RAM lanes of the GW1N SoundV netlist."""

import json
from pathlib import Path

module = json.loads(Path("build/screen/sound.json").read_text())["modules"]["soundv"]
cells = module["cells"].values()
blocks = [cell for cell in cells if cell["type"] == "SP"]
read = module["netnames"]["ram_data"]["bits"]
assert len(blocks) == 8 and len(read) == len(set(read)) == 32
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

lanes = {}
inputs = set()
addresses = set()
for block in blocks:
    pins = block["connections"]
    assert int(block["parameters"]["BIT_WIDTH"], 2) == 4
    offset = read.index(pins["DO"][0])
    assert offset % 4 == 0 and offset not in lanes
    assert pins["DO"][:4] == read[offset : offset + 4]
    assert consumed.isdisjoint(pins["DO"][4:])
    assert all(isinstance(bit, int) for bit in pins["DI"][:4])
    inputs.update(pins["DI"][:4])
    addresses.add(tuple(pins["AD"][2:]))
    lanes[offset] = pins["WRE"][0]

assert len(inputs) == 32 and len(addresses) == 1
assert len(set(addresses.pop())) == 12
assert len(set(lanes.values())) == 4
for offset in range(0, 32, 8):
    assert lanes[offset] == lanes[offset + 4]
print("PASS 8 x 4096x4 SP, DI/DO[3:0], 4 paired byte enables, shared address")

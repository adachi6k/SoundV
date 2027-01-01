"""Check the physical RAM lanes of the GW1N SoundV netlist."""

import json
import sys
from pathlib import Path

dual = sys.argv[1:] == ["1"]
area = Path("build/screen" if dual else "build/screen-small")
kind = "DPB" if dual else "SP"
module = json.loads((area / "sound.json").read_text())["modules"]["soundv"]
cells = module["cells"].values()
blocks = [cell for cell in cells if cell["type"] == kind]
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
        assert all(int(block["parameters"]["BIT_WIDTH_" + i], 2) == 4 for i in "01")
        data, code = ("A", "B") if pins["DOA"][0] in read else ("B", "A")
        assert pins["WRE" + code] == [ground]
        fetch_addresses.add(tuple(pins["AD" + code][2:]))
        instruction = pins["DO" + code]
        pins = {k: pins[k + data] for k in ("DO", "DI", "WRE", "AD")}
    else:
        assert int(block["parameters"]["BIT_WIDTH"], 2) == 4
    offset = read.index(pins["DO"][0])
    assert offset % 4 == 0 and offset not in lanes
    assert pins["DO"][:4] == read[offset : offset + 4]
    assert consumed.isdisjoint(pins["DO"][4:])
    if dual:
        assert instruction[:4] == fetch[offset : offset + 4]
        assert consumed.isdisjoint(instruction[4:])
    assert all(isinstance(bit, int) for bit in pins["DI"][:4])
    inputs.update(pins["DI"][:4])
    addresses.add(tuple(pins["AD"][2:]))
    lanes[offset] = pins["WRE"][0]

assert len(inputs) == 32 and len(addresses) == 1
if dual:
    assert len(fetch_addresses) == 1 and fetch_addresses != addresses
    assert len(set(fetch_addresses.pop())) == 12
assert len(set(addresses.pop())) == 12
assert len(set(lanes.values())) == 4
for offset in range(0, 32, 8):
    assert lanes[offset] == lanes[offset + 4]
print(f"PASS 8 x 4096x4 {kind}, DI/DO[3:0], 4 paired byte enables, shared address per port")

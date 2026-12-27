"""Check the GW5AST target and the routed pixel domain before publishing."""
from pathlib import Path
import hashlib
import re
import shutil
import sys

root = Path(sys.argv[1])
pnr = root / "impl/pnr"
quest = sys.argv[2:] == ["--quest"]
design = "screenv_board" if quest else "project"
report = (pnr / f"{design}.rpt.txt").read_text()
timing = (pnr / f"{design}_tr_content.html").read_text()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


require("<Part Number>: GW5AST-LV138PG484AC1/I0" in report and
        "<Device Version>: C" in report, "Unexpected target")
loader = quest or sys.argv[2:] == ["--loader"]
diagnostic = loader or sys.argv[2:] == ["--diagnostic"]
pairs = ("J14,H14", "J15,H15", "K17,J17", "G15,G16")
for i, pair in enumerate(pairs):
    if diagnostic and i == 3:
        pos, neg = "tmds_clk_p", "tmds_clk_n"
    else:
        prefix = "tmds_d" if diagnostic else "tmds"
        pos, neg = rf"{prefix}_p\[{i}\]", rf"{prefix}_n\[{i}\]"
    require(re.search(rf"^{pos}\s*\|\s*{neg}\s*\|\s*{pair}/", report, re.M),
            f"Wrong HDMI pair {i}")
require(re.search(r"^clk\s*\|\s*-\s*\|\s*V22/", report, re.M), "Wrong oscillator pin")
# The per-clock TNS tables omit some inter-clock paths on Gowin 1.9.11.
require(not re.search(r'<tr[^>]*class\s*=\s*"error"', timing, re.I),
        "Timing report includes violations. Inspect path slacks.")
cells = " ".join(re.sub("<[^>]+>", " ", timing).split())
fast, ref = ("serial", "reference") if diagnostic else ("fast", "ref20")
for name, mhz in (("pixel", "27.000"), (fast, "135.000"), (ref, "20.000")):
    require(re.search(rf"\b{name} Generated [\d.]+ {re.escape(mhz)} ", cells),
            f"Check generated clock {name}")
if loader:
    require("jtag_tck Base 50.000 20.000" in cells, "Missing 20 MHz JTAG constraint")
    location = "soc" if quest else "instrument"
    require(f"video_out/{location}/link/tap/u_gw_jtag/tck_pad_i" in cells, "Missing TAP")
if quest:
    for clock, freq in (("video", "86.000"), ("engine", "43.000")):
        require(re.search(rf"\b{clock} Generated [\d.]+ {re.escape(freq)} ", cells),
                f"Check generated clock {clock}")
        for check in ("Setup", "Hold"):
            require(f"{clock} {check} 0.000 0 " in cells, f"Check {clock} {check}")
for check in ("Setup", "Hold"):
    if loader:
        require(f"jtag_tck {check} 0.000 0 " in cells, f"Check JTAG {check} timing")
    require(f"pixel {check} 0.000 0 " in cells, f"Check {check} timing")
    if diagnostic:
        require(f"serial {check} 0.000 0 " in cells, f"Check serial {check} timing")
require("Bitstream generation completed" in (pnr / f"{design}.log").read_text(),
        "Gowin did not finish")
src = pnr / f"{design}.fs"
require(src.stat().st_size > 0, "Empty bitstream")
dst = root / "soundv-console138k-C.fs"
shutil.copyfile(src, dst)
image = dst.read_bytes()
if quest:
    user = int(re.search(rb"//UserCode: 0x([A-F0-9]+)", image).group(1), 16)
    require(user == int(re.search(rb"//CheckSum: 0x([A-F0-9]+)", image).group(1), 16),
            "USERCODE mismatch")
    (root / "usercode").write_text(hex(user))
digest = hashlib.sha256(image).hexdigest()
(root / "SHA256SUMS").write_text(f"{digest}  {dst.name}\n")
print("PASS", dst, digest)

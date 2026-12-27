"""Compare independent 138K route reports, including failed runs."""
from pathlib import Path
import re

out = Path("build/quest")
print("route   setup_ns   hold_ns   video_MHz   setup_errors   hold_errors")
for path in sorted(out.glob("*/impl/pnr/screenv_board_tr_content.html")):
    data = " ".join(re.sub("<[^>]+>", " ", path.read_text()).split())
    if "Hold Paths Table" not in data:
        continue
    setup, hold = [re.search(k+r" Paths Table .*?Data Delay 1 ([-0-9.]+)",data)[1]
                   for k in ("Setup","Hold")]
    fmax = re.search(r"video 86.000\(MHz\) ([0-9.]+)", data)[1]
    errors = [re.search(k + r" Violated Endpoints (\d+)", data)[1]
              for k in ("Setup", "Hold")]
    print(path.parents[2].name, setup, hold, fmax, *errors)

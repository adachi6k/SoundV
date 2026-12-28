"""Exercise the small4 source selection without an external LM checkout."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class RtlFilesTest(unittest.TestCase):
    def test_local_target_file_lists(self):
        build = ROOT / "build"
        build.mkdir(exist_ok=True)
        for layout in ("small", "parameterized", "legacy", "both"):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory(dir=build) as tmp:
                self.check_layout(Path(tmp), layout)

    def check_layout(self, lm, layout):
        board = lm / "target/tangnano9k"
        local = lm / "target/local_zmmul"
        small = lm / "target/small"
        board.mkdir(parents=True)
        paths = ["../../src/dvu.sv", "../fpga_common/rf_2r2w_multiport.sv",
                 "../../src/obi_xbar.sv"]
        (board / "rtl.f").write_text("\n".join(paths) + "\n")
        for path in paths:
            (board / path).resolve().parent.mkdir(parents=True, exist_ok=True)
            (board / path).touch()

        if layout != "small":
            local.mkdir()
            (local / "direct.sv").touch()
        replacements = [local / "no_div.sv", local / "rf_2r1w.sv"]
        if layout in ("legacy", "both"):
            for unit in replacements:
                unit.touch()
        if layout in ("small", "both"):
            small.mkdir()
            (small / "direct.sv").touch()

        subprocess.run(["bash", "rtl/files.sh", str(lm)], cwd=ROOT,
                       env=dict(os.environ, LM=str(lm)), check=True)
        lines = (lm / "soundv.f").read_text().splitlines()
        legacy = layout == "legacy"
        self.assertEqual("-DLM_LOCAL_ZMMUL" in lines, legacy)
        sources = [Path(line).resolve() for line in lines if line.endswith(".sv")]
        units = replacements if legacy else [board / path for path in paths[:2]]
        top = small if layout in ("small", "both") else local
        expected = [*units, board / paths[2], top / "direct.sv", ROOT / "rtl/soundv.sv"]
        self.assertEqual(sources, [path.resolve() for path in expected])

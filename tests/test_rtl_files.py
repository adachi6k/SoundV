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
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            lm = Path(tmp)
            board = lm / "target/tangnano9k"
            local = lm / "target/local_zmmul"
            board.mkdir(parents=True)
            local.mkdir()
            top = local / "direct.sv"
            top.touch()
            paths = ["../../src/dvu.sv", "../fpga_common/rf_2r2w_multiport.sv",
                     "../../src/obi_xbar.sv"]
            (board / "rtl.f").write_text("\n".join(paths) + "\n")
            for path in paths:
                (board / path).resolve().parent.mkdir(parents=True, exist_ok=True)
                (board / path).touch()

            for legacy in (False, True):
                with self.subTest(legacy=legacy):
                    units = [local / "no_div.sv", local / "rf_2r1w.sv"]
                    if legacy:
                        for unit in units:
                            unit.touch()
                    else:
                        units = [board / path for path in paths[:2]]
                    subprocess.run(["bash", "rtl/files.sh", tmp], cwd=ROOT,
                                   env=dict(os.environ, LM=tmp), check=True)
                    lines = (lm / "soundv.f").read_text().splitlines()
                    self.assertEqual("-DLM_LOCAL_ZMMUL" in lines, legacy)
                    sources = [Path(line).resolve() for line in lines if line.endswith(".sv")]
                    expected = [*units, board / paths[2], top, ROOT / "rtl/soundv.sv"]
                    self.assertEqual(sources, [path.resolve() for path in expected])

"""Check the Gowin report reader with synthetic excerpts, without vendor tools."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, "bench/gowin")
from report import HERE, check_timing, parse, summarize

REPORT = """<Part Number>: GW5AST-LV138PG484AC1/I0
<Device Version>: C
<Tool Version>: V1.9.11.03 Education
 Logic | 5374/138240 (4628 LUT, 746 ALU)
 --Logic Register as FF | 1852/138240
 --I/O Register as FF | 2/855
 BSRAM | 20/340
 DSP | 4/298
"""
TIMING = """<td>TC_CLOCK</td><td>Actived</td>
<td>create_clock -name cpu -period 37.037 [get_ports {clk}]</td>
<td>27.000(MHz)</td><td>50.073(MHz)</td>
<td>Numbers of Paths Analyzed</td><td>5248</td>
<td>Setup Violated Endpoints</td><td>0</td>
<td>Hold Violated Endpoints</td><td>0</td>
Setup Paths Table</a><td>1</td><td>17.066</td>
Hold Paths Table</a><td>1</td><td>0.189</td>
"""
LOG = "WARN  (PR1014) : Generic routing\nPlacement and routing completed\n"


class ReportTests(unittest.TestCase):
    def test_valid_report(self):
        row = parse(REPORT, TIMING, LOG)
        check_timing({"dsp32": row})
        self.assertEqual([row[k] for k in ("logic", "lut", "ff", "bsram", "dsp",
                                          "fmax_mhz", "setup_ns", "hold_ns", "paths_analyzed")],
                         [5374, 4628, 1854, 20, 4, 50.073, 17.066, 0.189, 5248])
        self.assertEqual(row["warnings"], {"PR1014": 1})
        self.assertIsNone(row["unconstrained_paths"])

    def test_timing_failures(self):
        for key, value in (("17.066", "-0.1"), ("0.189", "-0.1"), ("5248", "0"),
                           ("50.073", "26.999"), ("Setup Violated Endpoints</td><td>0",
                                                 "Setup Violated Endpoints</td><td>1"),
                           ("Hold Violated Endpoints</td><td>0",
                            "Hold Violated Endpoints</td><td>1")):
            with self.subTest(key=key):
                row = parse(REPORT, TIMING.replace(key, value), LOG)
                with self.assertRaisesRegex(ValueError, "timing failed"):
                    check_timing({"dsp32": row})

    def test_wrong_inputs(self):
        with self.assertRaisesRegex(ValueError, "wrong device"):
            parse(REPORT.replace("Version>: C", "Version>: B"), TIMING, LOG)
        with self.assertRaisesRegex(ValueError, "clock constraints"):
            parse(REPORT, TIMING.replace("37.037", "20.000"), LOG)
        with self.assertRaisesRegex(ValueError, "route failed"):
            parse(REPORT, TIMING, LOG + "ERROR: failed\n")

    def test_incomplete_manifest_and_changed_constraint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "BASELINE").write_text("1c239e2ea5e5cc8a99eb4f16a6688763c370ccc6")
            run = root / "old"
            (run / "impl/pnr").mkdir(parents=True)
            manifest = run / "SHA256SUMS"
            manifest.write_text("")
            with self.assertRaisesRegex(ValueError, "incomplete measurement manifest"):
                summarize(root)
            # Even internally consistent hashes cannot authorize a different clock.
            lines = []
            for name in ("soundv.sv", "shell.sv", "shell.cst", "run.tcl", "gw.log",
                         "impl/pnr/shell.rpt.txt", "impl/pnr/shell_tr_content.html", "shell.sdc"):
                data = (HERE / name).read_bytes() if name in ("shell.cst", "run.tcl") else b""
                (run / name).write_bytes(data)
                lines.append(f"{sha256(data).hexdigest()}  {name}\n")
            for bad in ("#" + lines[0][1:], "z" * 64 + lines[0][64:],
                        lines[0].replace("  ", " :")):
                with self.subTest(record=bad):
                    manifest.write_text(bad + "".join(lines[1:]))
                    with self.assertRaisesRegex(ValueError, "invalid checksum record"):
                        summarize(root)
            manifest.write_text("".join(lines + lines[:1]))
            with self.assertRaisesRegex(ValueError, "duplicate checksum"):
                summarize(root)
            manifest.write_text("0" * 64 + "".join(lines)[64:])
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                summarize(root)
            manifest.write_text("".join(lines))
            with self.assertRaisesRegex(ValueError, "shell.sdc"):
                summarize(root)


if __name__ == "__main__":
    unittest.main()

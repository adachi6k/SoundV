"""Extract comparable post-route measurements from Gowin Education reports."""
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILES = {
    "old": "",
    "default32": "",
    "small16": ",.SMALL_DSP(0),.RAM_KIB(16)",
    "dsp16": ",.SMALL_DSP(1),.RAM_KIB(16)",
    "dsp32": ",.SMALL_DSP(1),.RAM_KIB(32)",
}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def match(pattern, text):
    found = re.search(pattern, text)
    check(found, f"Missing report field {pattern}")
    return found[1]


def parse(report, timing, log):
    check("Placement and routing completed" in log and
          not re.search(r"^ERROR\b", log, re.M), "route failed")
    check("<Part Number>: GW5AST-LV138PG484AC1/I0" in report and
          "<Device Version>: C" in report, "wrong device")
    clock = (HERE / "shell.sdc").read_text().strip()
    check(re.findall(r"<td>TC_CLOCK</td>\s*<td>Actived</td>\s*<td>(.*?)</td>",
                     timing) == [clock], "unexpected clock constraints")

    def usage(name):
        return int(match(r"\n\s*" + name + r"\s*\| (\d+)/", report))

    result = {
        "tool": match(r"<Tool Version>: (.+)", report),
        "logic": usage("Logic"),
        "lut": int(match(r"\((\d+) LUT,", report)),
        "ff": usage("--Logic Register as FF") + usage("--I/O Register as FF"),
        "bsram": usage("BSRAM"),
        "dsp": usage("DSP"),
        "fmax_mhz": float(match(r"<td>27\.000\(MHz\)</td>\s*<td>([\d.]+)\(MHz\)", timing)),
        "paths_analyzed": int(match(r"Numbers of Paths Analyzed</td>\s*<td>(\d+)", timing)),
        "unconstrained_paths": None,  # No count in this report.
        "ports_without_io_delays": ["stim", "outbit"],
        "warnings": dict(collections.Counter(re.findall(r"^WARN\s+\((\w+)\)", log, re.M))),
    }
    for name in ["Setup", "Hold"]:
        slack = match(name + r" Paths Table</a>[\s\S]*?<td>1</td>\s*<td>([-\d.]+)", timing)
        failed = match(name + r" Violated Endpoints</td>\s*<td>(\d+)", timing)
        result[name.lower() + "_ns"] = float(slack)
        result[name.lower() + "_violations"] = int(failed)
    return result


def summarize(root):
    check((root / "BASELINE").read_text().strip() ==
          "1c239e2ea5e5cc8a99eb4f16a6688763c370ccc6", "wrong baseline")
    runs = {}
    for profile, options in PROFILES.items():
        directory = root / profile
        expected = {"soundv.sv", "shell.sv", "shell.sdc", "shell.cst", "run.tcl",
                    "gw.log", "impl/pnr/shell.rpt.txt", "impl/pnr/shell_tr_content.html"}
        lines = (directory / "SHA256SUMS").read_text().splitlines()
        records = {}
        for line in lines:
            record = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
            check(record, f"{profile} invalid checksum record")
            digest, name = record.groups()
            check(name not in records, f"{profile} duplicate checksum for {name}")
            records[name] = digest
        check(records.keys() == expected, f"{profile} incomplete measurement manifest")
        for name, digest in records.items():
            check(hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest,
                  f"{profile} checksum mismatch for {name}")
        for name in ["shell.sdc", "shell.cst", "run.tcl"]:
            check((directory / name).read_bytes() == (HERE / name).read_bytes(), name)
        wrapper = (HERE / "shell.sv.in").read_text().replace("@OPTIONS@", options)
        check((directory / "shell.sv").read_text() == wrapper, profile)
        package = directory / "soundv.sv"
        source = (root / "baseline" if profile == "old" else Path(".")) / "build/release"
        check(package.read_bytes() == (source / "soundv.sv").read_bytes(), "stale package")
        pnr = directory / "impl/pnr"
        row = parse((pnr / "shell.rpt.txt").read_text(),
                    (pnr / "shell_tr_content.html").read_text(),
                    (directory / "gw.log").read_text())
        row["sha256"] = hashlib.sha256(package.read_bytes()).hexdigest()
        runs[profile] = row
    check(len({r["tool"] for r in runs.values()}) == 1, "mixed tool versions")
    check(runs["old"]["sha256"] ==
          "6af062c60b81e28dc1a7c6fcfd2a698eababdc2552e39403a22d0ccceec371a5",
          "unexpected v0.1.1 package")
    return runs


def check_timing(data):
    for profile, row in data.items():
        check(row["paths_analyzed"] > 0 and row["fmax_mhz"] >= 27 and
              all(row[k + "_violations"] == 0 and row[k + "_ns"] >= 0
                  for k in ("setup", "hold")), f"{profile} timing failed")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    data = summarize(root)
    text = json.dumps(data, indent=2, sort_keys=True)
    (root / "summary.json").write_text(text + "\n")
    print(text)
    check_timing(data)

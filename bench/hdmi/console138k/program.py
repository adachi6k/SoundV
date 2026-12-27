"""Load the existing Console C image into volatile SRAM using openFPGALoader."""
import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path("build/console138k")
IMAGE = ROOT / "soundv-console138k-C.fs"


def loader(*options):
    result = subprocess.run(["openFPGALoader", "-b", "tangconsole", *options],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")
    print(result.stdout, flush=True)
    if result.returncode:
        raise SystemExit(f"openFPGALoader failed on {options[0]}")
    return result.stdout


def check_target(output):
    ids = re.findall(r"(?im)^\s*idcode\s+0x([0-9a-f]+)\s*$", output)
    if len(ids) != 1 or int(ids[0], 16) != 0x1081B:
        raise SystemExit("Expected a single GW5AST-138 on the JTAG chain")


def check_status(output):
    status = re.search(r"after program sram: displayReadReg ([0-9a-fA-F]{8})", output)
    # GW5A configuration status bit 13 is DONE_FINAL, bits 0 and 19 signal CRC errors.
    if not status or (int(status[1], 16) & 0x82001) != 0x2000:
        raise SystemExit("SRAM configuration status unconfirmed. Inspect loader output.")


def main():
    if not IMAGE.is_file():
        raise SystemExit("Missing image. Run make console138k first.")
    digest = hashlib.sha256(IMAGE.read_bytes()).hexdigest()
    if (ROOT / "SHA256SUMS").read_text().split() != [digest, IMAGE.name]:
        raise SystemExit("Image digest mismatch")
    with IMAGE.open("rb") as stream:
        header = stream.read(1024).splitlines()
    if (b"//Device Version: C" not in header or
            b"//Part Number: GW5AST-LV138PG484AC1/I0" not in header):
        raise SystemExit("Expected a GW5AST-138C PG484A image")
    print("Image SHA256 OK", digest, flush=True)
    check_target(loader("--detect"))
    check_status(loader("--write-sram", "--verbose", str(IMAGE)))
    print("SRAM DONE_FINAL asserted. HDMI output requires separate verification.")


if __name__ == "__main__":
    main()

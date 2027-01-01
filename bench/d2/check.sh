#!/bin/bash
set -euo pipefail
out=build/d2
compare() {
  local bank=$1 image=$2 name=$3 n=$4 events=bench/d2/$3.txt
  echo "D2 $name"
  "$out/render" "$n" "$events" <"$bank" >"$out/$name.raw"
  for fast in 1 0; do
    "$out/obj/Vprobe" "$image" "$out/$name.raw" "$events" "$n" "$fast"
  done
}
compare "$1" "$out/audio.bin" resume 64
compare "$1" "$out/audio.bin" stress 12000
compare "$1" "$out/audio.bin" edge 8600
compare "$1" "$out/audio.bin" warning 4096

# Removing lower-priority effects on the warning lane must change nothing.
awk '$2 != "03000002" && $2 != "03000007" && $2 != "03000013"' \
    bench/d2/warning.txt >"$out/filtered.txt"
"$out/render" 4096 "$out/filtered.txt" <"$1" >"$out/filtered.raw"
cmp "$out/filtered.raw" "$out/warning.raw"
# Prove that the warning itself is audible in the diagnostic fixture.
grep -v 03000014 "$out/filtered.txt" >"$out/fire.txt"
"$out/render" 4096 "$out/fire.txt" <"$out/fixture.bank" >"$out/fire.raw"
"$out/render" 4096 "$out/filtered.txt" <"$out/fixture.bank" >"$out/alert.raw"
if cmp -s "$out/fire.raw" "$out/alert.raw"; then exit 1; fi

python3 -B tests/d2_bank.py "$out/clip.bank"
python3 bench/d2/bank.py "$out/clip.bank" "$out/engine.bin" "$out/clip.bin"
compare "$out/clip.bank" "$out/clip.bin" clip 512
python3 -c 'import struct
frames = list(struct.iter_unpack("<hh",open("build/d2/clip.raw","rb").read()))
assert any(l == -32768 for l,r in frames) and any(r == 32767 for l,r in frames)'
echo "PASS warning priority, signed stereo clipping and invalid bank rejection"

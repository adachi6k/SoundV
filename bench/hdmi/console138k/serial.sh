#!/bin/bash
set -eu
out=build/console138k
iverilog -g2012 -s tb_serial -o "$out/serial" bench/hdmi/console138k/tb_serial.sv "$out/tx.v" "${GW5A_SIM:-/opt/gowin_edu/IDE/simlib/gw5a/prim_sim.v}"
vvp "$out/serial"

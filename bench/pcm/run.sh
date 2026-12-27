#!/bin/bash
set -eu
for dual in 0 1; do
    output=build/pcm$dual
    iverilog -g2012 -s test -Ptest.DUAL=$dual -o "$output" bench/pcm/{pcm,test}.sv
    for channels in 0 4 8 16 32; do
        for edge in 0 1; do
            build/vectors "$channels" "$edge" > "$output.hex"
            vvp "$output" +hex="$output.hex" +count="$channels"
        done
    done
    yosys -p "read_verilog -sv bench/pcm/pcm.sv; chparam -set DUAL $dual pcm; synth_gowin -top pcm -json $output.json; stat" > "$output.log"
done

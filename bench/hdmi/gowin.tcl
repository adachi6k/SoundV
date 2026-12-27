set_device GW1NR-LV9QN88PC6/I5 -device_version C
foreach f {sound.v tx.v pll.v demo.sv board.v} {
    add_file -type verilog $f
}
add_file -type cst board.cst
add_file -type sdc board.sdc
set_option -top_module board
set_option -verilog_std sysv2017
run all

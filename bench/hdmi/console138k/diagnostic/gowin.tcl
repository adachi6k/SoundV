set_device GW5AST-LV138PG484AC1/I0 -device_version C
foreach f {tmds.sv sound.v tx.v demo.sv board.sv} {
    add_file -type verilog $f
}
add_file -type cst board.cst
add_file -type sdc board.sdc
set_option -top_module screenv_board
set_option -verilog_std sysv2017
set_option -timing_driven 1
run all

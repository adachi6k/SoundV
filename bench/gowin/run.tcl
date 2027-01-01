set_device GW5AST-LV138PG484AC1/I0 -device_version C
add_file -type verilog soundv.sv
add_file -type verilog shell.sv
add_file -type cst shell.cst
add_file -type sdc shell.sdc
set_option -top_module shell
set_option -output_base_name shell
set_option -synthesis_tool gowinsynthesis
set_option -verilog_std sysv2017
set_option -multi_file_compilation_unit 1
set_option -timing_driven 1
set_option -place_option 2
set_option -route_option 2
set_option -replicate_resources 0
run all

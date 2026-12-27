create_clock -name osc -period 20.000 [get_ports {clk}]
create_generated_clock -name ref20 -source [get_ports {clk}] -master_clock osc -multiply_by 2 -divide_by 5 [get_nets {ref20}]
create_generated_clock -name fast -source [get_nets {ref20}] -master_clock ref20 -multiply_by 54 -divide_by 8 [get_nets {serial_clk}]
create_generated_clock -name pixel -source [get_nets {serial_clk}] -master_clock fast -divide_by 5 [get_nets {pixel_clk}]

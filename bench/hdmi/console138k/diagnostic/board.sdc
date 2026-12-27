create_clock -name oscillator -period 20.000 [get_ports {clk}]
create_generated_clock -name reference -source [get_ports {clk}] -master_clock oscillator -multiply_by 2 -divide_by 5 [get_nets {ref20}]
create_generated_clock -name pixel -source [get_nets {ref20}] -master_clock reference -multiply_by 54 -divide_by 40 [get_nets {pixel_clk}]
create_generated_clock -name serial -source [get_nets {ref20}] -master_clock reference -multiply_by 54 -divide_by 8 [get_nets {serial_clk}]

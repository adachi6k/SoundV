create_clock -name ref -period 37.037 [get_ports {clk}]
set_false_path -from [get_ports {resetn}]
create_clock -name pixel -period 37.037 [get_pins {divider/CLKOUT}]

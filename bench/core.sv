`include "obi_pkg.sv"
module core(input logic clk, rst, input obi_pkg::obi_resp_t resp,
            output obi_pkg::obi_req_t bus);
    LM_obi_wrapper #(
        .ENABLE_DEBUG(0), .ENABLE_BEXT(0), .ENABLE_BTB(0),
        .ENABLE_ZICOND(0), .ENABLE_AEXT(0), .SRAM_MASK(32'hffff_c000),
        .LSU_FORWARD_MASK(32'hffff_c000)
    ) cpu (
        .clk, .rst, .obi_req_o(bus), .obi_resp_i(resp),
        .jtag_tck(1'b0), .jtag_tms(1'b0), .jtag_tdi(1'b0), .jtag_trst_n(1'b0),
        .jtag_tdo(), .ndmreset_o(), .mtime_irq(1'b0), .mtime_stop(),
        .mexternal_irq(1'b0), .msoftware_irq(1'b0), .sexternal_irq(1'b0),
        .mtime_value(64'b0)
    );
endmodule

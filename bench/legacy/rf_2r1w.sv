// LM adapter. Both producers commit at CM on a one-cycle local memory.
// The testbench checks exclusivity and load response identity every cycle.
module rf_2r2w (
    output logic [31:0] rdata0, rdata1,
    input logic [4:0] ridx0, ridx1,
    input logic wen0, bypass0_en, wen1,
    input logic [4:0] widx0, widx1,
    input logic [31:0] wdata0, wdata1,
    input logic rd0_wb1_match, rd1_wb1_match, clk
);
`ifdef RV32E
    localparam int AW = 4;
`else
    localparam int AW = 5;
`endif
    wire [4:0] dst = wen1 ? widx1 : widx0;
    wire [31:0] data = wen1 ? wdata1 : wdata0;
    wire write = (wen0 || wen1) && dst != 0;
    wire [31:0] bank0, bank1;
    dist_ram_1r1w #(.Width(32), .Depth(1 << AW)) read0 (
        .dout(bank0), .ra(ridx0[AW-1:0]), .clk, .wa(dst[AW-1:0]), .we(write), .din(data));
    dist_ram_1r1w #(.Width(32), .Depth(1 << AW)) read1 (
        .dout(bank1), .ra(ridx1[AW-1:0]), .clk, .wa(dst[AW-1:0]), .we(write), .din(data));

    // Keep LM's separate same-cycle forwarding conditions for dispatch.
    assign rdata0 = ridx0 == 0 ? 0 :
                    bypass0_en && widx0 == ridx0 ? wdata0 :
                    rd0_wb1_match ? wdata1 : bank0;
    assign rdata1 = ridx1 == 0 ? 0 :
                    bypass0_en && widx0 == ridx1 ? wdata0 :
                    rd1_wb1_match ? wdata1 : bank1;
endmodule

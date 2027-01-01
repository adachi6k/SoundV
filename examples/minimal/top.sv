// Single-cycle writes and combinational status reads. All ports use clk.
module top #(
    parameter int unsigned CLOCK_KHZ = 27000,
    parameter int unsigned RAM_KIB = 32,
    parameter logic [31:0] BASE = 32'h1000_0200
) (
    input logic clk, rst, write_en,
    input logic [31:0] addr, wdata,
    output logic [31:0] rdata,
    output logic signed [15:0] left, right,
    output logic valid
);
    logic [31:0] status, sample;
    wire selected = addr[31:5] == BASE[31:5] && addr[1:0] == 0;
    assign rdata = (selected && addr[4:0] == 4) ? status : 0;

    soundv #(.CLOCK_KHZ(CLOCK_KHZ), .RAM_KIB(RAM_KIB)) audio (
        .clk, .rst, .host_we(write_en && selected), .host_addr(addr[4:0]),
        .host_wdata(wdata), .status, .sample, .sample_valid(valid)
    );
    assign left = sample[15:0];
    assign right = sample[31:16];
endmodule

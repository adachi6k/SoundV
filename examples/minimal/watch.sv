// Test-only signals align the C reference with firmware FIFO accesses.
module watch(
    input logic clk, rst, write_en,
    input logic [31:0] addr, wdata,
    output logic [31:0] rdata,
    output logic signed [15:0] left, right,
    output logic valid, taken, pushed,
    output logic [31:0] word
);
    top dut(.*);
    always_ff @(posedge clk) begin
        taken <= dut.audio.take;
        pushed <= dut.audio.push;
        word <= dut.audio.commands[dut.audio.cr[1:0]];
    end
endmodule

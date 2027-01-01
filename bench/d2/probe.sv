// Observe the actual RAM writes and pre-pop occupancy, including startup.
module probe(input logic clk,rst,host_we,fast,
 input logic [4:0] host_addr, input logic [31:0] host_wdata,
 output logic [31:0] status, sample, addr,
 output logic sample_valid, pushed, wr,
 output logic [3:0] level);
 soundv #(.CLOCK_KHZ(27000),.RAM_KIB(32)) dut(.*);
 always_ff @(posedge clk) begin
    pushed <= dut.push;
    wr <= dut.local_ram && |dut.mask;
    addr <= dut.bus.a.addr;
    level <= dut.used;
    if (dut.collision) $fatal(1,"fetch/store collision");
 end
 // Profiling only. Normal mode leaves the 48 kHz timer in charge.
 always @(negedge clk) begin
    if (fast) force dut.pop = dut.used != 0;
    else release dut.pop;
 end
endmodule

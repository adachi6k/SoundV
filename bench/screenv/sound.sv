// Simulation-only adapter. Keep Vsound and the trace format stable for C++.
module sound (
    input logic clk, rst, host_we,
    input logic [4:0] host_addr,
    input logic [31:0] host_wdata,
    output logic [31:0] status, sample,
    output logic sample_valid
`ifdef GAME_TEST
    ,output logic cmd_valid, generated,
    output logic [31:0] cmd_data
);
    soundv #(.CLOCK_KHZ(27000), .RAM_KIB(16)) ip(.*);
    always_ff @(posedge clk) begin
        cmd_valid <= ip.take;
        cmd_data <= ip.commands[ip.cr[1:0]];
        generated <= ip.push;
    end
`elsif SOUND_SIM
    ,input logic fast
);
    soundv #(.RAM_KIB(16)) ip(.*);
    // The profile runner drains the FIFO immediately. ScreenV uses real time.
    always @(negedge clk) begin
        if (fast) force ip.pop = ip.used != 0;
        else release ip.pop;
    end
    logic [31:0] cycle;
    always @(posedge clk) begin
        cycle <= rst ? 0 : cycle + 1;
        if (!rst) begin
            if (ip.fault) $fatal(1, "audio port or FIFO fault");
            if (ip.control) $display("SV %0d run %0d", cycle, host_wdata[0]);
            if (ip.offer) $display("SV %0d offer %08x", cycle, host_wdata);
            if (ip.take) $display("SV %0d command %08x", cycle, ip.commands[ip.cr[1:0]]);
            if (ip.push) $display("SV %0d push %08x", cycle, ip.bus.a.wdata);
        end
    end
    always @(negedge clk) if (!rst && sample_valid)
        $display("SV %0d out %08x", cycle - 1, sample);
`else
);
    soundv #(.CLOCK_KHZ(27000), .RAM_KIB(16)) ip(.*);
`endif
endmodule

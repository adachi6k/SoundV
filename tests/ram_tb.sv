`timescale 1ns/1ps
module ram_tb #(parameter WORDS = 4096, parameter CLOCK_KHZ = 50000);
    reg clk = 0, rst = 1, host_we = 0, gsri = 0;
    reg [4:0] host_addr = 0;
    reg [31:0] host_wdata = 0, image [0:WORDS-1];
    wire [31:0] status, sample;
    wire sample_valid;
    GSR GSR(.GSRI(gsri));
    soundv dut(.*);
    always #(500000.0 / CLOCK_KHZ) clk = ~clk;

    integer i, n = 0;
    reg [31:0] want, base;
    initial begin
        string path;
        if (!$value$plusargs("image=%s", path)) $fatal(1, "missing image");
        $readmemh(path, image);
        repeat (5) @(negedge clk);
        gsri = 1;
        repeat (5) @(negedge clk);
        rst = 0;
        host_we = 1;
        host_addr = 16;
        for (i = 0; i < WORDS; i = i + 1) begin
            host_wdata = image[i];
            @(negedge clk);
        end
        host_addr = 0;
        host_wdata = 1;
        @(negedge clk);
        host_we = 0;
        repeat (CLOCK_KHZ + 4096) begin
            @(negedge clk);
            if (status[3] !== 0) $fatal(1, "fault %h", status);
            if (sample_valid) begin
                base = 32'h12345678 + (n / 7) * 32'h01010101;
                case (n % 7)
                    0: want = base;
                    1: want = {base[31:8], 8'ha1};
                    2: want = {base[31:16], 16'hb2a1};
                    3: want = {base[31:24], 24'hc3b2a1};
                    4: want = 32'hd4c3b2a1;
                    5: want = 32'hd4c35aa5;
                    6: want = 32'h96e15aa5;
                endcase
                if (n >= 28) want = 32'h12345678 + (n - 28) * 32'h01010101;
                if (sample !== want) $fatal(1, "PCM %0d got %h expected %h", n, sample, want);
                n = n + 1;
                if (n == 32) begin
                    $display("PASS GW1N 32 mapped RAM reads via PCM");
                    $finish;
                end
            end
        end
        $fatal(1, "timeout after %0d results", n);
    end
endmodule

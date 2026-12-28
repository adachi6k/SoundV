// Only public pins are used. The firmware repeats the first queued stereo word.
module tb_soundv;
    bit clk, rst = 1, host_we;
    logic [4:0] host_addr;
    logic [31:0] host_wdata, status, sample;
    logic sample_valid;
    soundv dut(.*);
    always #1 clk = !clk;

    task automatic write(input logic [4:0] addr, input logic [31:0] data);
        host_we = 1;
        host_addr = addr;
        host_wdata = data;
        @(negedge clk);
        host_we = 0;
    endtask

    initial begin
        int previous, count;
        repeat (8) @(negedge clk);
        rst = 0;
        if (status != 0) $fatal(1, "reset");
        write(12, 3);
        if (status != 8) $fatal(1, "unaligned upload");
        write(0, 0);
        write(16, 'h100000b7); // lui x1,0x10000
        write(16, 'h0000a103); // wait for a command
        write(16, 'h00217113);
        write(16, 'hfe010ce3);
        write(16, 'h0040a183); // lw x3,4(x1)
        write(16, 'h0000a103); // wait for FIFO space
        write(16, 'h00117113);
        write(16, 'hfe011ce3);
        write(16, 'h0030a423); // sw x3,8(x1)
        write(16, 'hff1ff06f); // jump to the FIFO poll
        write(0, 1);
        write(8, 'h7654fedc);
        previous = 0;
        count = 0;
        for (int i=1; i<=14000; i++) begin
            @(negedge clk);
            if (status[3]) $fatal(1, "fault during playback");
            if (sample_valid) begin
                if (sample != 'h7654fedc || status != 5) $fatal(1, "PCM mismatch");
                if (count != 0 && i-previous != 1041 && i-previous != 1042)
                    $fatal(1, "sample timing");
                previous = i;
                count++;
            end
        end
        if (count < 12) $fatal(1, "too few samples");
        repeat (4) write(8, 1);
        if (!status[1]) $fatal(1, "command FIFO full");
        write(8, 1);
        if (!status[3]) $fatal(1, "missing overflow fault");
        write(0, 0);
        if (status != 0 || sample_valid || sample != 0) $fatal(1, "stop");
        $display("PASS SoundV host interface and 48 kHz PCM");
        $finish;
    end
endmodule

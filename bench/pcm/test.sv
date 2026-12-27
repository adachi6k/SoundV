module test #(parameter bit DUAL = 0);
    bit clk, start, rst = 1;
    logic [5:0] count;
    logic [11:0] destination, addr;
    logic [31:0] wdata, rdata, mem [0:8319];
    logic done, we;
    integer cycles, previous, golden, interval;
    string image;
    pcm #(.DUAL(DUAL)) dut(.*);
    always #1 clk = !clk;
    always @(posedge clk) begin
        cycles <= cycles + 1;
        if (cycles > 50000) $fatal(1, "timeout");
        rdata <= mem[addr];
        if (!rst && we) begin
            if (done ? addr !== destination :
                (addr >= 5*count || addr % 5 != 1)) $fatal(1, "bad store");
            mem[addr] <= wdata;
        end
    end
    initial begin
        if (!$value$plusargs("hex=%s", image) ||
            !$value$plusargs("count=%d", count)) $fatal;
        $readmemh(image, mem);
        cycles = 0;
        golden = 4096;
        repeat (4) @(negedge clk);
        rst = 0;
        start = 1;
        for (int frame = 0; frame < 128; frame++) begin
            destination = 512 + frame;
            do @(negedge clk); while (!done);
            @(negedge clk);
            if (frame > 0) begin
                interval = cycles - previous;
                if (interval != (DUAL ? 8 : 9)*count + 2) $fatal(1, "interval");
            end
            previous = cycles;
            if (mem[destination] !== mem[golden])
                $fatal(1, "frame %0d got %h expected %h", frame, mem[destination], mem[golden]);
            golden++;
            for (int i = 0; i < count; i++) begin
                if (mem[5*i+1] !== mem[golden]) $fatal(1, "phase %0d", i);
                golden++;
            end
        end
        $display("dual=%d channels=%d cycles=%0d PASS", DUAL, count, interval);
        $finish;
    end
endmodule

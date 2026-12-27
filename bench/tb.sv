module tb;
    bit clk, rst = 1;
    obi_pkg::obi_req_t bus;
    obi_pkg::obi_resp_t resp;
    core dut(.*);
    logic [31:0] mem [0:4095];
    string image;
    initial begin
        if (!$value$plusargs("hex=%s", image)) $fatal;
        $readmemh(image, mem);
        repeat (8) @(negedge clk);
        rst = 0;
    end
    always #1 clk = !clk;
    logic valid; logic [31:0] data;
    assign resp.rvalid = valid;
    assign resp.rdata = data;
    assign resp.gnt = !rst;
    assign resp.err = 0;
    wire [11:0] word_idx = bus.a.addr[13:2];
`ifdef DIRECT
    wire collision = dut.cpu.wb_wbwren && dut.cpu.wb_ldwren &&
                     dut.cpu.wb_wbdst != 0 && dut.cpu.wb_lddst != 0;
    always @(posedge clk) if (!rst) begin
        if (collision) $display("dual %0d %0d", dut.cpu.wb_wbdst, dut.cpu.wb_lddst);
        if (dut.cpu.cm_ld_commit && (!dut.cpu.mm_lddone ||
            dut.cpu.cm_icode[11:7] != dut.cpu.mm_lddst))
            $fatal(1, "load response not aligned to commit");
`ifdef ONE_WB
        if (dut.cpu.wb_wbwren && dut.cpu.wb_ldwren)
            $fatal(1, "simultaneous writes to single port");
`endif
    end
    wire commit = dut.cpu.cm_cmvld;
    wire [31:0] pc = dut.cpu.cm_instpc;
`else
    wire commit = dut.cpu.lm_core.cm_cmvld;
    wire [31:0] pc = dut.cpu.lm_core.cm_instpc;
`endif
    always @(posedge clk) begin
        if ($time > 2000000) $fatal(1, "timeout");
        if (!rst && commit)
            $display("%0d %08x", $time/2, pc);
        valid <= bus.req && !rst;
        if (bus.req && !rst) begin
            data <= mem[word_idx];
            if (bus.a.we && bus.a.be == 4'hf)
                $display("store %08x %08x", bus.a.addr, bus.a.wdata);
            if (bus.a.we && bus.a.addr == 32'h10000000) begin
                $display("result %08x", bus.a.wdata);
                $finish;
            end else if (bus.a.addr[31:14] != 18'h20000)
                $fatal(1, "address %x", bus.a.addr);
            else if (bus.a.we)
                for (int i=0; i<4; i++)
                    if (bus.a.be[i]) mem[word_idx][8*i+:8] <= bus.a.wdata[8*i+:8];
        end
    end
endmodule

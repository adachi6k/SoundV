`timescale 1ns/1ps
// Replace only the physical JTAG loader with equivalent bus transactions.
module soundv_link(input logic clk, rst, input logic [3:0] status,
                   output logic [39:0] reply, output logic we,
                   output logic [4:0] addr, output logic [31:0] data);
    logic [31:0] image [4096];
    initial begin
        $readmemh("audio.hex",image);
        reply=0; we=0;
        wait(!rst);
        for (int i=0; i<4096; i++) begin
            @(negedge clk);
            addr=16; data=image[i]; we=1;
        end
        @(negedge clk); addr=0; data=1;
        @(negedge clk); we=0;
    end
    task key(input logic [31:0] value);
        @(negedge clk); addr=8; data=value; we=1;
        @(negedge clk); we=0;
    endtask
endmodule

module tb;
    bit clk, vclk, eng_clk, rst=1;
    wire [31:0] report_data;
    always #43 clk=!clk;
    always #13.5 vclk=!vclk;
    always @(posedge vclk) eng_clk<=!eng_clk;
    screenv_probe dut(.clk,.rst,.vclk,.eng_clk,.vrst(rst),.report_data,
        .hs(),.vs(),.de(),.red(),.green(),.blue(),.pcm(),.pcm_valid());
    integer n=0;
    always @(posedge clk) if (!rst) begin
        if (dut.audio_status[3]) $fatal(1,"audio fault");
        if (dut.enqueue) begin
            $display("command %x", dut.bus.a.wdata);
            case(n)
                0: if (dut.bus.a.wdata!=32'h01000000) $fatal;
                1: if (dut.bus.a.wdata!=32'h03000000) $fatal;
                2: if (dut.bus.a.wdata!=32'h01000001) $fatal;
            endcase
            n<=n+1;
        end
        if (dut.local_fire && dut.report_port) begin
            $display("report %x",dut.bus.a.wdata);
            if (dut.bus.a.wdata[31:24]==8'hee) $fatal;
        end
    end
    initial begin
        repeat(20) @(negedge clk);
        rst=0;
        wait(report_data[31:24]==8'h50);
        dut.link.key(4);
        wait(n==2);
        dut.link.key(16);
        wait(n==3);
        wait(report_data[31:24]==8'h51);
        if (report_data[3:0]!=5) $fatal;
        $display("PASS ScreenV host -> sound");
        $finish;
    end
    initial begin
        repeat(18000000) @(posedge clk);
        $fatal(1,"timeout pc %x",dut.lm.lm_core.cm_instpc);
    end
endmodule

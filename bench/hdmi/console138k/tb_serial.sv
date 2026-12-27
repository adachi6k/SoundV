// GW5A functional models, ideal 5x clock. Compare words at the encoder and pins.
`timescale 1ns/1ps
module tb_serial;
    reg fast = 0, ready = 0, global_ok = 0;
    wire pixel;
    always #4 fast = ~fast;
    GSR GSR(.GSRI(global_ok));
    CLKDIV #(.DIV_MODE("5")) div5(.HCLKIN(fast), .RESETN(ready), .CALIB(1'b0), .CLKOUT(pixel));
    reg [7:0] startup = 0;
    always @(posedge pixel or negedge ready)
        if (!ready) startup <= 0;
        else startup <= {startup[6:0],1'b1};
    reg [9:0] x = 0;
    reg [9:0] y = 0;
    wire [3:0] serial, p, n;
    hdmi_tx tx(.clk(pixel),.clk_x5(fast),.reset(!startup[7]),.cc_swap(1'b0),.control(4'd0),
        .hsync(x>=736 && x<798),.vsync(y==1),.active(x<720 && y>=2),
        .r_data(x[7:0]),.g_data(~x[7:0]),.b_data(x[8:1]),
        .pcm_fs(x==350),.pcm_l(24'h123400),.pcm_r(24'habcd00),
        .clock(serial[3]),.data(serial[2:0]),.clock_n(),.data_n());
    for (genvar i=0;i<4;i++) begin
        ELVDS_OBUF pad(.I(serial[i]),.O(p[i]),.OB(n[i]));
    end
    integer count=0, checked=0, delay_words=-1;
    reg [39:0] history[0:16383];
    always @(posedge pixel) begin
        x <= x==857 ? 0 : x+1;
        if (x==857) y <= y+1;
        history[count] = tx.u_ser.data_in_reg;
        count = count+1;
    end

    reg [39:0] captured = 0;
    integer last=0, edge_count=0;
    always @(fast) begin
        #1;
        edge_count=edge_count+1;
        for (integer i=0;i<4;i=i+1)
            captured[10*i+:10]={p[i],captured[10*i+1+:9]};
        if (count>3000) begin
            if ((^p)===1'bx || n!==~p) $fatal(1,"invalid differential pair");
            if (captured[39:30]==10'b0000011111) begin
                if (checked>0 && edge_count-last!=10) $fatal(1,"clock slip");
                last=edge_count;
                if (delay_words<0)
                    for (integer j=1;j<=10;j=j+1)
                        if (captured===history[count-j]) delay_words=j;
                if (delay_words<0 || captured!==history[count-delay_words])
                    $fatal(1,"TMDS mismatch at %d latency %d",count,delay_words);
                checked=checked+1;
            end
        end
    end
    initial begin
        #20 global_ok=1;
        #80 ready=1;
        #440000;
        if (checked<7900) $fatal(1,"too few symbols");
        $display("PASS GW5A OSER10, ELVDS, %0d words",checked);
        $finish;
    end
endmodule

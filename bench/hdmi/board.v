module board(input clk, resetn, output [3:0] tmds_p, tmds_n);
    wire fast, pixel, locked;
    pll source(clk, fast, locked);
    CLKDIV #(.DIV_MODE("5")) divider(.HCLKIN(fast), .RESETN(locked), .CALIB(1'b0), .CLKOUT(pixel));
    wire ready = locked && resetn;
    reg [7:0] startup = 0;
    always @(posedge pixel or negedge ready)
        if (!ready) startup <= 0;
        else startup <= {startup[6:0],1'b1};
    wire [3:0] serial;
    demo instrument(.clk(pixel), .fast(fast), .rst(!startup[7]), .serial(serial));
    genvar i;
    generate for (i=0; i<4; i=i+1) begin: pairs
        ELVDS_OBUF pair_out(.I(serial[i]), .O(tmds_p[i]), .OB(tmds_n[i]));
    end endgenerate
endmodule

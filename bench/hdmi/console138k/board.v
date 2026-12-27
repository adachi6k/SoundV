// Tang Console, port 0. Keep OSER10 FCLK and PCLK on the same divider.
module board(input clk, output [3:0] tmds_p, tmds_n);
    wire ref20, serial_clk, pixel_clk, ref_ok, tx_ok;
    console_pll #(.INPUT_MHZ("50"), .MULT(20), .DIV(50)) reference
        (clk, 1'b0, ref20, ref_ok);
    console_pll #(.INPUT_MHZ("20"), .MULT(54), .DIV(8)) transmitter
        (ref20, !ref_ok, serial_clk, tx_ok);
    wire ready = ref_ok && tx_ok;
    CLKDIV #(.DIV_MODE("5")) pixel_divider(
        .HCLKIN(serial_clk), .RESETN(ready), .CALIB(1'b0), .CLKOUT(pixel_clk));
    reg [7:0] startup = 0;
    always @(posedge pixel_clk or negedge ready)
        if (!ready) startup <= 0;
        else startup <= {startup[6:0],1'b1};
    wire [3:0] serial;
    demo instrument(.clk(pixel_clk), .fast(serial_clk), .rst(!startup[7]), .serial(serial));
    genvar i;
    generate for (i=0; i<4; i=i+1) begin: pairs
        ELVDS_OBUF pair_out(.I(serial[i]), .O(tmds_p[i]), .OB(tmds_n[i]));
    end endgenerate
endmodule

module console_pll #(parameter INPUT_MHZ="50", MULT=20, DIV=50)
    (input clk, reset, output freq_out, locked);
    PLL #(.FCLKIN(INPUT_MHZ), .IDIV_SEL(1), .FBDIV_SEL(1), .MDIV_SEL(MULT),
          .CLKFB_SEL("INTERNAL"), .CLKOUT0_EN("TRUE"), .ODIV0_SEL(DIV),
          .CLKOUT1_EN("FALSE"), .CLKOUT2_EN("FALSE"), .CLKOUT3_EN("FALSE"))
    synth(.CLKIN(clk), .RESET(reset), .CLKOUT0(freq_out), .LOCK(locked),
          .ENCLK0(1'b1), .ENCLK1(1'b1), .ENCLK2(1'b1), .ENCLK3(1'b1),
          .ENCLK4(1'b1), .ENCLK5(1'b1), .ENCLK6(1'b1),
          .CLKFB(1'b0), .RESET_I(1'b0), .RESET_O(1'b0), .PLLPWD(1'b0),
          .IDSEL(6'd0), .FBDSEL(6'd0), .MDSEL(7'd0), .MDSEL_FRAC(3'd0),
          .ODSEL0(7'd0), .ODSEL0_FRAC(3'd0), .ODSEL1(7'd0), .ODSEL2(7'd0),
          .ODSEL3(7'd0), .ODSEL4(7'd0), .ODSEL5(7'd0), .ODSEL6(7'd0),
          .DT0(4'd0), .DT1(4'd0), .DT2(4'd0), .DT3(4'd0),
          .PSSEL(3'd0), .PSDIR(1'b0), .PSPULSE(1'b0),
          .SSCPOL(1'b0), .SSCON(1'b0), .SSCMDSEL(7'd0), .SSCMDSEL_FRAC(3'd0),
          .ICPSEL(6'd0), .LPFRES(3'd0), .LPFCAP(2'd0));
endmodule

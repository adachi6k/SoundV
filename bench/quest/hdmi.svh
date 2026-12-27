    wire [29:0] hdmi;
    logic [9:0] word_out [0:3], basic [0:2];
    logic [8:0] frames;
    logic old_vs;
    always_ff @(posedge pixel_clk) begin
        old_vs <= tx_vs;
        if (prst) frames <= 0;
        else if (tx_vs && !old_vs && frames<300) frames <= frames+1'b1;
    end
    hdmi_tx encoder(.hdmi, .reset(prst), .clk(pixel_clk), .clk_x5(serial_clk),
        .cc_swap(1'b0), .control(4'b0), .active(tx_de), .hsync(tx_hs), .vsync(tx_vs),
        .r_data(tx_rgb[23:16]), .g_data(tx_rgb[15:8]), .b_data(tx_rgb[7:0]),
        .pcm_fs(pcm_valid), .pcm_l({pcm[15:0],8'd0}), .pcm_r({pcm[31:16],8'd0}),
        .clock(), .data(), .clock_n(), .data_n());
    for (genvar c=0;c<3;c++) begin : enc
        screenv_tmds channel (.clk(pixel_clk),.rst(prst),.de(tx_de),
            .control(c==0 ? {~tx_vs,~tx_hs} : 2'b00), .data(tx_rgb[8*c+:8]),.symbol(basic[c]));
        always_ff @(posedge pixel_clk) word_out[c] <= frames<300 ? basic[c] : hdmi[10*c+:10];
    end

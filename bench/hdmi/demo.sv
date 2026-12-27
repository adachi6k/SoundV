// 720x480p, VIC 2. All state except the serializer uses the pixel clock.
module demo #(parameter FRAMES = 120)(input wire clk, fast, rst, output wire [3:0] serial
`ifdef VERILATOR
    ,output wire [29:0] symbols, output wire [31:0] sample, output wire sample_valid,
    output wire [31:0] status, output wire [4:0] command
`endif
);
`ifndef VERILATOR
    wire [31:0] sample, status;
    wire sample_valid;
    wire [4:0] command;
`endif
    reg [9:0] x, y;
    wire frame = x==857 && y==524;
    always @(posedge clk) begin
        if (rst || frame) begin x<=0; y<=0; end
        else if (x==857) begin x<=0; y<=y+1; end
        else x<=x+1;
    end

    // Stream through the normal loader port including zero fill for BSS.
    reg [31:0] rom [0:511], word_q;
    initial $readmemh("build/hdmi/fw.hex",rom);
    reg [12:0] step;
    reg [7:0] dwell;
    reg [2:0] scene;
    reg send;
    wire uploading = step>=1 && step<=4096;
    wire start = step==4097;
    wire [12:0] index = step-1;
    assign command = scene==0 ? 1 : scene==1 ? 2 : scene==2 ? 4 : scene==3 ? 8 : 7;
    always @(posedge clk) begin
        word_q <= rom[step[8:0]];
        if (rst) begin step<=0; dwell<=0; scene<=0; send<=0; end
        else begin
            if (step<4098) step<=step+1;
            send<=start;
            if (frame) begin
                if (dwell==FRAMES-1) begin
                    dwell<=0;
                    scene<=scene==4 ? 0 : scene+1;
                    send<=1;
                end else dwell<=dwell+1;
            end
        end
    end
    sound engine(.clk(clk),.rst(rst),.host_we(uploading || start || send),
        .host_addr(uploading ? 5'd16 : start ? 5'd0 : 5'd8),
        .host_wdata(uploading ? (index<512 ? word_q : 0) : start ? 1 : {27'b0,command}),
        .status(status),.sample(sample),.sample_valid(sample_valid));

    // Peak hold per video frame. Display absolute level relative to -6 dBFS.
    reg [6:0] peak_l, peak_r, left, right;
    function automatic [6:0] level(input [15:0] value);
        reg [15:0] mag;
        begin
            mag=value[15] ? -value : value;
            level=|mag[15:14] ? 127 : mag[13:7];
        end
    endfunction
    always @(posedge clk) begin
        if (rst || frame) begin
            left<=rst ? 0 : peak_l;
            right<=rst ? 0 : peak_r;
            peak_l<=0; peak_r<=0;
        end
        if (!rst && sample_valid) begin
            if (frame || level(sample[15:0])>peak_l) peak_l<=level(sample[15:0]);
            if (frame || level(sample[31:16])>peak_r) peak_r<=level(sample[31:16]);
        end
    end

    // 256 x 128 one-bit type layer. The illuminated row follows the command.
    reg glyphs [0:32767];
    initial $readmemb("build/hdmi/panel.bin",glyphs);
    wire [9:0] u=x-104, v=y-48;
    reg ink;
    reg [9:0] px, py;
    reg de, hs, vs;
    always @(posedge clk) begin
        ink<=glyphs[{v[8:2],u[8:1]}];
        px<=u; py<=v;
        de<=x<720 && y<480;
        hs<=x>=736 && x<798;
        vs<=y>=489 && y<495;
    end
    wire [9:0] row=py-72;
    wire focus=row<200 && row>=scene*40 && row<scene*40+40;
    wire meter=(py>=288 && py<312) || (py>=328 && py<352);
    wire [9:0] mx=px-48;
    wire [6:0] amplitude=py<320 ? left : right;
    reg [23:0] rgb;
    always @* begin
        rgb=24'h081424;
        if (px<512 && py<384) begin
            if (focus) rgb=24'h144357;
            if (ink) rgb=focus || py<48 ? 24'hf3fafc : 24'h80a6bf;
            if (py>=52 && py<56 || focus && px<6) rgb=24'h39e6be;
            if (meter && mx<448 && mx[3:0]<13)
                rgb=mx<amplitude*4 ? (mx>=384 ? 24'hffae55 : 24'h39e6be) : 24'h1c344b;
            if (py>=372 && px<dwell*4) rgb=24'h39e6be;
        end
        if (status[3]) rgb=24'hbe133c;
    end

    hdmi_tx tx(.reset(rst),.clk(clk),.clk_x5(fast),.cc_swap(1'b0),.control(4'b0),
        .active(de),.hsync(hs),.vsync(vs),.r_data(rgb[23:16]),.g_data(rgb[15:8]),.b_data(rgb[7:0]),
        .pcm_fs(sample_valid),.pcm_l({sample[15:0],8'd0}),.pcm_r({sample[31:16],8'd0}),
        .clock(serial[3]),.data(serial[2:0]),.clock_n(),.data_n());
`ifdef VERILATOR
    assign symbols=tx.u_ser.data_in_reg[29:0];
`endif
endmodule

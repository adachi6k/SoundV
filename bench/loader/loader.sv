// SoundV volatile loader. Commands are one 41-clock Gowin ER2 scan each.
// No CPU debug module. All accesses go through the normal SoundV host port.
module soundv_scan (
    input wire tck, tdi, shift,
    input wire [39:0] reply,
    output wire tdo,
    output reg [39:0] packet,
    output reg request = 0
);
    // As in LM's Gowin USER2 interface, capture TDI on the falling edge
    // and discard the leading stale sample. The final input bit is padding.
    reg delayed;
    reg [40:0] dr;
    reg [5:0] count = 0;
    (* ASYNC_REG = "TRUE" *) reg [39:0] reply_meta, reply_sync;
    assign tdo = dr[0];
    always @(negedge tck) delayed <= tdi;
    always @(posedge tck) begin
        reply_meta <= reply;
        reply_sync <= reply_meta;
        // Ignore test_logic_reset_o as in LM. Idle clocks delimit scans.
        if (shift) begin
            dr <= {delayed,dr[40:1]};
            if (count<42) count <= count+1'b1;
        end else begin
            dr <= {1'b0,reply_sync};
            if (count==41 && dr[40:33]!=0) begin
                packet <= dr[40:1];
                request <= ~request;
            end
            count <= 0;
        end
    end
endmodule

module soundv_loader (
    input wire clk, rst, request,
    input wire [39:0] packet,
    input wire [3:0] status,
    output wire [39:0] reply,
    output reg we, output reg [4:0] addr, output reg [31:0] data
);
    localparam [2:0] EMPTY=0, LOAD=1, FILL=2, READY=3, PLAY=4, ERROR=5;
    reg [2:0] state;
    reg [12:0] words;
    reg [3:0] mode;
    reg [31:0] crc;
    reg [5:0] bits_left;
    // The parallel packet remains stable until another full DR scan.
    // A scan at <= 1 MHz leaves over 1000 pixel clocks for this transfer.
    (* ASYNC_REG = "TRUE" *) reg [2:0] sync;
    reg [39:0] inbox;
    wire [31:0] value = inbox[31:0];
    assign reply = {16'h5356,words,state,mode,status};
    always @(posedge clk) begin
        sync <= {sync[1:0],request};
        inbox <= packet;
        we <= 0;
        if (rst) begin
            state <= EMPTY;
            words <= 0;
            bits_left <= 0;
            mode <= 0;
            sync <= 0;
        end else begin
            if (bits_left!=0) begin
                crc <= (crc>>1) ^ (crc[0] ? 32'hedb88320 : 0);
                bits_left <= bits_left-1'b1;
            end
            if (sync[2]!=sync[1]) begin
                case (inbox[39:32])
                    8'h51: if (value==32'h53564c31) begin
                        we <= 1; addr <= 0; data <= 0;
                        state <= LOAD; words <= 0; mode <= 0;
                        crc <= 32'hffffffff; bits_left <= 0;
                    end
                    8'h52: if (state==LOAD && words<4096 && bits_left==0) begin
                        we <= 1; addr <= 16; data <= value;
                        words <= words+1'b1;
                        crc <= crc ^ value; bits_left <= 32;
                    end else if (state!=PLAY) state <= ERROR;
                    8'h53: if (state==LOAD && words!=0 && bits_left==0 &&
                                  value==~crc && !status[3]) begin
                        state <= words==4096 ? READY : FILL;
                    end else if (state!=PLAY) state <= ERROR;
                    8'h54: if (state==READY && !status[3] && value<16) begin
                        we <= 1; addr <= 0; data <= 1;
                        mode <= value[3:0]; state <= PLAY;
                    end
                    8'h55: if (state==PLAY && !status[1]) begin
                        we <= 1; addr <= 8; data <= value;
                    end
                    default: ;
                endcase
            end else if (state==FILL) begin
                we <= 1; addr <= 16; data <= 0;
                words <= words+1'b1;
                if (words==4095) state <= READY;
            end
        end
    end
endmodule

module soundv_link (
    input wire clk, rst, input wire [3:0] status,
    output wire [39:0] reply, output wire we,
    output wire [4:0] addr, output wire [31:0] data
);
    wire tck, tdi, tdo, shift, request;
    wire [39:0] packet;
    gowin_jtag_shim tap(.jtck(tck),.jtdi(tdi),.jreset(),
        .jshift_capture(shift),.jtdo_er2(tdo),.jtdo_er1(1'b0),
        .jidle_er1(),.jidle_er2(),.jupdate(),.jen_er1(),.jen_er2());
    soundv_scan scan(.tck,.tdi,.tdo,.shift,.packet,.request,.reply);
    soundv_loader loader(.clk,.rst,.status,.packet,.request,.reply,.we,.addr,.data);
endmodule

`timescale 1ns/1ps
module tb;
    reg clk=0, rst=1, shift=0, tck=0, tdi=0;
    reg [3:0] status=0;
    wire tdo, request, we;
    wire [39:0] packet,reply;
    wire [4:0] addr;
    wire [31:0] data;
    integer writes=0, starts=0, cmds=0;
    always #5 clk=~clk;
    soundv_scan scan(.*);
    soundv_loader loader(.*);
    always @(posedge clk) if (we) begin
        case (addr)
            0: begin
                if (data==1) begin
                    if (writes!=4096) $fatal(1,"partial start");
                    starts=starts+1;
                end else writes=0;
                status<=data;
            end
            16: begin
                if (status[0]) $fatal(1,"write while running");
                if (data!=(writes==0 ? 32'h34333231 : 0)) $fatal(1,"bad RAM data");
                writes=writes+1;
            end
            8: begin
                if (data!=7) $fatal(1,"bad command");
                cmds=cmds+1;
            end
            default: $fatal(1,"bad port");
        endcase
    end
    task cycle(input bit b);
        begin #43; tck=1; #10; tdi=b; #36; tck=0; end
    endtask
    task send(input [39:0] p,input integer n);
        integer i;
        begin
            repeat (8) cycle(0);
            shift=1;
            for (i=0;i<n;i=i+1) cycle(i<40 ? p[i] : 0);
            shift=0;
            repeat (8) cycle(0);
        end
    endtask
    initial begin
        #121; rst=0;
        send(40'h5153564c31,40);
        if(reply[10:8]!=0) $fatal(1,"partial scan");
        send(40'h5153564c31,41);
        send(40'h5234333231,41);
        send(40'h5400000001,41);
        if(starts!=0 || writes!=1) $fatal(1,"early start");
        send(40'h5300000000,41);
        send(40'h5400000001,41);
        if(starts!=0 || reply[10:8]!=5) $fatal(1,"bad CRC");
        send(40'h5153564c31,41);
        send(40'h5234333231,41);
        send(40'h539be3e0a3,41);
        #42000;
        if(writes!=4096 || reply[10:8]!=3) $fatal(1,"fill");
        send(40'h5400000001,41);
        send(40'h5500000007,41);
        send(40'h5234333231,41);
        if(starts!=1 || cmds!=1 || reply!=40'h5356800411) $fatal(1,"play %h",reply);
        send(40'h5153564c31,41);
        if(status!=0 || reply[10:8]!=1 || writes!=0) $fatal(1,"restart");
        send(40'h5234333231,42);
        if(writes!=0) $fatal(1,"too many scan clocks");
        send(40'h5234333231,41);
        repeat(4095) send(40'h5200000000,41);
        if(writes!=4096) $fatal(1,"full load");
        send(40'h532761fdca,41);
        if(reply[10:8]!=3) $fatal(1,"full image CRC");
        send(40'h5400000000,41);
        if(starts!=2) $fatal(1,"full image start");
        send(40'h5153564c31,41);
        send(40'h5234333231,41);
        repeat(4096) send(40'h5200000000,41);
        if(writes!=4096 || reply[10:8]!=5) $fatal(1,"overrun accepted");
        $display("PASS loader");
        $finish;
    end
endmodule

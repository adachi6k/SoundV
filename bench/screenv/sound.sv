// Prototype peripheral for the fixed-latency small4 core.
// Local requests and host writes share the ScreenV 50 MHz clock.
`include "obi_pkg.sv"
module sound(input logic clk, rst, host_we,
`ifdef GAME_TEST
             output logic cmd_valid, generated, output logic [31:0] cmd_data,
`endif
`ifdef SOUND_SIM
             input logic fast,
`endif
             input logic [4:0] host_addr, input logic [31:0] host_wdata,
             output logic [31:0] status, sample, output logic sample_valid);
    obi_pkg::obi_req_t bus;
    obi_pkg::obi_resp_t resp;
    logic run, valid, playing, fault, ram_result;
    logic [31:0] data, ram_data, ram [0:4095], commands [0:3], samples [0:7];
    logic [12:0] upload;
    logic [2:0] cr, cw;
    logic [3:0] pr, pw;
    logic [15:0] phase;
    wire [2:0] queued = cw - cr;
    wire [3:0] used = pw - pr;
    wire control = host_we && host_addr == 0;
    wire offer = host_we && host_addr == 8;
    wire active = run && !rst && !control;
    wire fire = active && bus.req;
    wire take = fire && !bus.a.we && bus.a.addr == 'h10000004 && queued != 0;
    wire push = fire && bus.a.we && bus.a.addr == 'h10000008;
    wire poll = fire && !bus.a.we && bus.a.addr == 'h10000000;
`ifdef GAME_TEST
    always_ff @(posedge clk) begin
        cmd_valid <= take;
        cmd_data <= commands[cr[1:0]];
        generated <= push;
    end
`endif
    // Clock rate in kHz minus the 48 kHz phase increment.
`ifdef SOUND_27MHZ
    localparam logic [15:0] threshold = 26952;
`else
    localparam logic [15:0] threshold = 49952;
`endif
    wire tick = playing && phase >= threshold;
`ifdef SOUND_SIM
    wire pop = fast ? used != 0 : tick;
`else
    wire pop = tick;
`endif
    wire local_ram = fire && bus.a.addr[31:14] == 18'h20000;
    wire loading = !rst && !run && host_we && host_addr == 16 && upload < 4096;
    wire [11:0] idx = loading ? upload[11:0] : bus.a.addr[13:2];
    wire [3:0] mask = loading ? 4'hf : local_ram && bus.a.we ? bus.a.be : 0;
    wire [31:0] wdata = loading ? host_wdata : bus.a.wdata;

    assign status = {28'd0, fault, playing, queued == 4, run};
    assign resp.gnt = active;
    assign resp.rvalid = valid;
    assign resp.rdata = ram_result ? ram_data : data;
    assign resp.err = 0;
    core dut(.clk, .rst(!active), .bus, .resp);

    always_ff @(posedge clk) begin
        ram_data <= ram[idx];
        for (int i=0; i<4; ++i)
            if (mask[i]) ram[idx][8*i+:8] <= wdata[8*i+:8];
        ram_result <= local_ram;
        valid <= fire;
        sample_valid <= 0;
        if (rst || control) begin
            run <= !rst && host_wdata[0];
            upload <= 0;
            cr <= 0;
            cw <= 0;
            pr <= 0;
            pw <= 0;
            phase <= 0;
            playing <= 0;
            fault <= 0;
            sample <= 0;
        end else begin
            if (host_we && host_addr == 12) begin
                if (run || host_wdata >= 16384 || host_wdata[1:0] != 0)
                    fault <= 1;
                else upload <= host_wdata[14:2];
            end
            if (loading) upload <= upload + 1;
            else if (host_we && host_addr == 16) fault <= 1;
            if (offer) begin
                if (!run || queued == 4) fault <= 1;
                else begin
                    commands[cw[1:0]] <= host_wdata;
                    cw <= cw + 1;
                end
            end
            if (take) cr <= cr + 1;
            if (fire && !local_ram) begin
                if (poll) data <= {30'b0, queued != 0, used == 8};
                else if (take) data <= commands[cr[1:0]];
                else if (!push) fault <= 1;
            end
            if (push) begin
                if (used == 8 || bus.a.be != 15) fault <= 1;
                else begin
                    samples[pw[2:0]] <= bus.a.wdata;
                    pw <= pw + 1;
                end
            end
            if (used >= 4) playing <= 1;
            if (playing) phase <= tick ? phase - threshold : phase + 16'd48;
            if (pop) begin
                sample_valid <= 1;
                sample <= used == 0 ? 0 : samples[pr[2:0]];
                if (used == 0) fault <= 1;
                else pr <= pr + 1;
            end
        end
    end

`ifdef SOUND_SIM
    logic [31:0] cycle;
    always @(posedge clk) begin
        cycle <= rst ? 0 : cycle + 1;
        if (!rst) begin
            if (fault) $fatal(1, "audio port or FIFO fault");
            if (control) $display("SV %0d run %0d", cycle, host_wdata[0]);
            if (offer) $display("SV %0d offer %08x", cycle, host_wdata);
            if (take) $display("SV %0d command %08x", cycle, commands[cr[1:0]]);
            if (push) $display("SV %0d push %08x", cycle, bus.a.wdata);
        end
    end
    always @(negedge clk) if (!rst && sample_valid)
        $display("SV %0d out %08x", cycle - 1, sample);
`endif
endmodule

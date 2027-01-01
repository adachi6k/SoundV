// Single-clock SoundV peripheral. All addresses are byte offsets.
// The local LM adapter must grant requests and return data one cycle later.
`include "obi_pkg.sv"
module soundv #(
    parameter int unsigned CLOCK_KHZ = 50000,
    parameter bit SMALL_DSP = 1,
    parameter int unsigned RAM_KIB = 32
) (
    input logic clk, rst, host_we,
    input logic [4:0] host_addr,
    input logic [31:0] host_wdata,
    output logic [31:0] status, sample,
    output logic sample_valid
);
    if (CLOCK_KHZ < 48 || CLOCK_KHZ > 65536) begin : invalid_clock
        initial $error("CLOCK_KHZ must be between 48 and 65536");
    end
    if (RAM_KIB != 16 && RAM_KIB != 32) begin : invalid_ram
        initial $error("RAM_KIB must be 16 or 32");
    end
    localparam int unsigned AW = RAM_KIB == 32 ? 13 : 12;
    localparam int unsigned WORDS = 1 << AW;
    localparam logic [31:0] RAM_BASE = 32'h8000_0000;
    function automatic logic in_ram(input logic [31:0] addr);
        return addr[31:AW+2] == RAM_BASE[31:AW+2];
    endfunction

    obi_pkg::obi_req_t bus;
    obi_pkg::obi_resp_t resp;
    logic run, valid, playing, fault, ram_result;
    logic [31:0] data, ram_data, instruction, commands [0:3], samples [0:7];
    logic [AW:0] upload; // Extra bit marks a full upload without wrapping.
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
    // One accumulator step per clock. The 48 kHz strobe has <=1 clock jitter.
    localparam logic [15:0] threshold = 16'(CLOCK_KHZ - 48);
    wire tick = playing && phase >= threshold;
    wire pop = tick;
    wire local_ram = fire && in_ram(bus.a.addr);
    wire loading = !rst && !run && host_we && host_addr == 16 && !upload[AW];
    wire [AW-1:0] idx = loading ? upload[AW-1:0] : bus.a.addr[AW+1:2];
    logic fetch_fault, collision, fetch;
    logic [AW-1:0] word_index;
    wire [3:0] mask = loading ? 4'hf : local_ram && bus.a.we && !collision ? bus.a.be : 0;
    wire [31:0] wdata = loading ? host_wdata : bus.a.wdata;

    assign status = {28'd0, fault, playing, queued == 4, run};
    assign resp.gnt = active;
    assign resp.rvalid = valid;
    assign resp.rdata = ram_result ? ram_data : data;
    assign resp.err = 0;
    if (SMALL_DSP) begin : gen_small_dsp
        obi_pkg::obi_req_t ibus;
        obi_pkg::obi_resp_t iresp;
        logic fetch_valid;
        assign fetch = active && ibus.req;
        assign word_index = ibus.a.addr[AW+1:2];
        assign fetch_fault = fetch && !in_ram(ibus.a.addr);
        // A fetch and a store to the same physical word are outside LM's
        // contract. Suppress the entire store, even for a single byte.
        assign collision = fetch && local_ram && bus.a.we && word_index == idx;
        always_ff @(posedge clk) fetch_valid <= fetch;
        assign iresp.gnt = active;
        assign iresp.rvalid = fetch_valid;
        assign iresp.rdata = instruction;
        assign iresp.err = 0;
        core_dual #(.DSP(1)) dsp(
            .clk, .rst(!active), .ibus, .iresp, .dbus(bus), .dresp(resp)
        );
    end else begin : gen_small
        assign fetch = 0;
        assign word_index = 0;
        assign fetch_fault = 0;
        assign collision = 0;
        core dsp(.clk, .rst(!active), .bus, .resp);
    end

    // Keep the enable local to each byte RAM. A store holds the data
    // output, avoiding read-before-write mode on GW5AST dual-port RAM.
    for (genvar i = 0; i < 4; ++i) begin : gen_ram
        logic [7:0] ram [0:WORDS-1];
        always_ff @(posedge clk) begin
            if (mask[i]) ram[idx] <= wdata[8*i+:8];
            else ram_data[8*i+:8] <= ram[idx];
        end
        if (SMALL_DSP) begin : gen_fetch
            always_ff @(posedge clk)
                if (fetch) instruction[8*i+:8] <= ram[word_index];
        end
    end

    always_ff @(posedge clk) begin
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
                if (run || host_wdata >= WORDS * 4 || host_wdata[1:0] != 0)
                    fault <= 1;
                else upload <= {1'b0, host_wdata[AW+1:2]};
            end
            if (loading) upload <= upload + 1;
            else if (host_we && host_addr == 16) fault <= 1;
            if (fetch_fault || collision) fault <= 1;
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
endmodule

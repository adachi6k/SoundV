// Area comparison only. One synchronous 32-bit RAM port, word addresses.
// Voice descriptors start at word 0, using the RV32 layout in mixer.h.
// The caller supplies a valid frame destination and 0..32 voices.
module pcm #(parameter bit DUAL = 0) (
    input logic clk, rst, start,
    input logic [5:0] count,
    input logic [11:0] destination,
    output logic done, we,
    output logic [11:0] addr,
    output logic [31:0] wdata,
    input logic [31:0] rdata
);
    typedef enum logic [3:0] {IDLE, BASE, PHASE, STEP, MASK, GAINS,
                              FETCH, UPDATE, LEFT, RIGHT, STORE} state_t;
    state_t state;
    logic [5:0] remaining;
    logic [11:0] descriptor, dest;
    logic [12:0] base, index_mask;
    logic [31:0] phase, step, gains;
    logic high_half;
    logic signed [15:0] sample;
    logic signed [28:0] left, right;
    wire [12:0] index = base + (phase[28:16] & index_mask);
    wire signed [15:0] gain = (!DUAL && state == RIGHT) ? gains[31:16] : gains[15:0];
    wire signed [31:0] product = sample * gain;
    wire signed [31:0] second = sample * $signed(gains[31:16]);

    function automatic [15:0] clip(input logic signed [28:0] sum);
        if (sum > 29'sd4194303) clip = 16'h7fff;
        else if (sum < -29'sd4194304) clip = 16'h8000;
        else clip = sum[22:7];
    endfunction

    always @* begin
        we = state == UPDATE || state == STORE;
        addr = descriptor;
        case (state)
            PHASE, UPDATE: addr = descriptor + 1;
            STEP: addr = descriptor + 2;
            MASK: addr = descriptor + 3;
            GAINS: addr = descriptor + 4;
            FETCH: addr = index[12:1];
            STORE: addr = dest;
            default: ;
        endcase
        wdata = state == STORE ? {clip(right), clip(left)} : phase + step;
        done = state == STORE;
    end

    always_ff @(posedge clk) begin
        if (rst) state <= IDLE;
        else case (state)
            IDLE: if (start) begin
                descriptor <= 0;
                dest <= destination;
                remaining <= count;
                left <= 0;
                right <= 0;
                state <= count == 0 ? STORE : BASE;
            end
            BASE: state <= PHASE;
            PHASE: begin base <= rdata[13:1]; state <= STEP; end
            STEP: begin phase <= rdata; state <= MASK; end
            MASK: begin step <= rdata; state <= GAINS; end
            GAINS: begin index_mask <= rdata[12:0]; state <= FETCH; end
            FETCH: begin
                gains <= rdata;
                high_half <= index[0];
                state <= UPDATE;
            end
            UPDATE: begin
                sample <= high_half ? rdata[31:16] : rdata[15:0];
                state <= LEFT;
            end
            LEFT, RIGHT: begin
                if (state == LEFT)
                    left <= left + {{5{product[31]}}, product[31:8]};
                if (DUAL || state == RIGHT) begin
                    if (DUAL) right <= right + {{5{second[31]}}, second[31:8]};
                    else right <= right + {{5{product[31]}}, product[31:8]};
                    descriptor <= descriptor + 5;
                    remaining <= remaining - 1;
                    state <= remaining == 1 ? STORE : BASE;
                end else state <= RIGHT;
            end
            STORE: state <= IDLE;
            default: state <= IDLE;
        endcase
    end
endmodule

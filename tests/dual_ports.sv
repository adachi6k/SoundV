// The directed firmware must exercise real concurrent requests. Check this
// separately from the end-to-end PCM comparison, which also passes on one port.
module dual_ports(input logic clk, active, fetch, ram_access, store, collision,
                  input logic [3:0] mask,
                  input logic fetch_reply, request, reply, loading);
    bit overlap_read, overlap_write;
    bit previous_fetch, previous_request, saw_collision;
    always @(posedge clk) begin
        if (loading && (fetch || request)) $fatal(1, "host and CPU own RAM");
        if (active && (fetch_reply != previous_fetch || reply != previous_request))
            $fatal(1, "RAM response must follow its request by one clock");
        previous_fetch <= fetch;
        previous_request <= request;
        if (collision) begin
            if (mask != 0 || saw_collision) $fatal(1, "unexpected RAM write or collision");
            saw_collision <= 1;
        end
        if (active && fetch && ram_access) begin
            if (store) overlap_write <= 1;
            else overlap_read <= 1;
        end
    end
    final begin
        if (!overlap_read || !overlap_write) $fatal(1, "no concurrent RAM access");
        if (!saw_collision) $fatal(1, "no collision exercised");
        $display("PASS concurrent RAM, one-cycle responses and collision suppression");
    end
endmodule

bind soundv dual_ports monitor(
    .clk, .active, .fetch, .ram_access(local_ram),
    .store(bus.a.we), .collision, .mask, .loading,
    .fetch_reply(gen_small_dsp.fetch_valid), .request(fire), .reply(valid)
);

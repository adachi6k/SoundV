// The directed firmware must exercise real concurrent requests. Check this
// separately from the end-to-end PCM comparison, which also passes on one port.
module dual_ports(input logic clk, active, fetch, ram_access, store, collision);
    bit overlap_read, overlap_write;
    always @(posedge clk) begin
        if (active && collision) $fatal(1, "unexpected fetch/store collision");
        if (active && fetch && ram_access) begin
            if (store) overlap_write <= 1;
            else overlap_read <= 1;
        end
    end
    final begin
        if (!overlap_read || !overlap_write) $fatal(1, "no concurrent RAM access");
        $display("PASS simultaneous fetch with load and store");
    end
endmodule

bind soundv dual_ports monitor(
    .clk, .active, .fetch, .ram_access(local_ram),
    .store(bus.a.we), .collision
);

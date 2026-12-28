// Local request/response fields used by SoundV's one-cycle port.
// The public Goma LM core exposes separate instruction and data pins.
`ifndef SOUNDV_LOCAL_PORT
`define SOUNDV_LOCAL_PORT
package obi_pkg;
    typedef struct packed {
        logic [31:0] addr, wdata;
        logic [3:0] be;
        logic we;
    } address_t;
    typedef struct packed {
        logic req;
        address_t a;
    } obi_req_t;
    typedef struct packed {
        logic gnt, rvalid, err;
        logic [31:0] rdata;
    } obi_resp_t;
endpackage
`endif

    wire [31:0] audio_status, loader_data;
    wire [39:0] loader_reply;
    wire [4:0] loader_addr;
    wire loader_we;
    soundv_link link(.clk, .rst, .status(audio_status[3:0]), .reply(loader_reply),
                     .we(loader_we), .addr(loader_addr), .data(loader_data));
    // The JTAG host owns firmware upload. In PLAY, op 55 delivers game
    // inputs to ScreenV. Only ScreenV can write the command FIFO.
    wire input_event = loader_we && loader_addr == 8;
    logic [31:0] controls;
    always_ff @(posedge clk)
        if (rst || !audio_status[0]) controls <= 0;
        else if (input_event) controls <= loader_data;
    wire audio_port = bus.a.be == 15 && (bus.a.we ? addr == 32'h10000208 :
                       (addr == 32'h10000204 || addr == 32'h10000214));
    wire enqueue = local_fire && audio_port && bus.a.we && audio_status[0];
    wire loading_audio = loader_we && !input_event;
    sound engine(.clk, .rst, .host_we(loading_audio || enqueue),
        .host_addr(loading_audio ? loader_addr : 5'd8),
        .host_wdata(loading_audio ? loader_data : bus.a.wdata),
        .status(audio_status), .sample(pcm), .sample_valid(pcm_valid));

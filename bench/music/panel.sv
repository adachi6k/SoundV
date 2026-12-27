    // Advance the display on consumed samples, independently of video refresh.
    reg [12:0] subdivision;
    reg [8:0] row;
    always @(posedge clk) begin
        if (rst) begin subdivision<=0; row<=0; end
        else if (sample_valid) begin
            subdivision <= subdivision==5999 ? 0 : subdivision+1'b1;
            if (subdivision==5999) row <= row==335 ? 0 : row+1'b1;
        end
    end
    wire rag = row>=200;
    wire [9:0] progress = rag ? (row-200)*3 + ((row-200)>>1) : row*2 + (row>>1);
    reg [71:0] active_keys;
    always @(posedge clk) if (frame) active_keys <= key_rom;
    reg [23:0] rgb, key_color;
    always @* begin
        key_color = 24'h102037;
        // KEYS
        rgb = 24'h081424;
        if (px<512 && py<384) begin
            if (py>=60 && py<104 && !rag || py>=108 && py<152 && rag)
                rgb = px<6 ? 24'h39e6be : 24'h144357;
            if (ink) rgb = py<48 || (py<104 && !rag) || (py>=104 && rag) ?
                           24'hf3fafc : 24'h80a6bf;
            if (py>=44 && py<47) rgb=24'h39e6be;
            if (py>=176 && py<268) rgb=key_color;
            if (py>=288 && py<312 || py>=328 && py<352)
                if (px>=48 && px<496 && px[3:0]<13)
                    rgb=px-48 < ((py<320 ? left : right)*4) ?
                        (px>=432 ? 24'hffae55 : 24'h39e6be) : 24'h1c344b;
            if (py>=374 && px<progress) rgb=24'h39e6be;
        end
        if (status[3]) rgb=24'hbe133c;
    end

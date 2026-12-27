// Simulation stops at the ten parallel inputs of each Gowin serializer.
module OSER10 #(parameter GSREN="false", LSREN="false")(
    input wire RESET,PCLK,FCLK,D0,D1,D2,D3,D4,D5,D6,D7,D8,D9,output wire Q);
    assign Q=1'b0;
endmodule

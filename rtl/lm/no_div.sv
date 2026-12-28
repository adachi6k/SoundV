// Only valid with DIV/REM decoded as illegal instructions.
module dvu(output logic ea_dvbusy, input logic ea_dvinstvld,
           input logic [4:0] ea_dvdst, input logic [31:0] ea_aop, ea_bop,
           input logic [2:0] ea_funct3,
           output logic ex_dvdonePPP, ex_dvdonePP, ex_dvdoneP, ex_dvdone,
           output logic [4:0] ex_dvdst, output logic [31:0] ex_dvdata,
           input logic clk, rst);
    assign {ea_dvbusy, ex_dvdonePPP, ex_dvdonePP, ex_dvdoneP,
            ex_dvdone, ex_dvdst, ex_dvdata} = '0;
endmodule

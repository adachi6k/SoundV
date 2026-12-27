"""Transform private build copies only. Input and output names depend on GHDL and Yosys."""
import sys
from pathlib import Path
from rom import mux

if len(sys.argv) != 2 or sys.argv[1] not in ("status", "logic", "tone", "show"):
    raise SystemExit("Use diagnostic/build.sh")
root = Path(__file__).resolve().parents[4]
if Path.cwd() != root / "build" / ("console138k-" + sys.argv[1]):
    raise SystemExit("Only run in the diagnostic build directory")

p = Path('board.sv')
s = p.read_text()
s = s[:s.index('    wire vs, de;')]+"""    wire [29:0] hdmi;
    wire [23:0] rgb;
    wire de_out,hs_out,vs_out;
    demo instrument(.clk(pixel_clk),.rst(prst),.fast(serial_clk),.serial(),
                    .raw_rgb(rgb),.raw_de(de_out),.raw_hs(hs_out),.raw_vs(vs_out),.hdmi(hdmi));
    logic [8:0] frames;
    logic old_vs;
    always_ff @(posedge pixel_clk) begin
        old_vs <= vs_out;
        if (prst) frames <= 0;
        else if (vs_out && !old_vs && frames<300) frames <= frames+1'b1;
    end
    logic [9:0] word_out [0:3], basic [0:2];
    for (genvar c=0;c<3;c++) begin : enc
        screenv_tmds channel (.clk(pixel_clk),.rst(prst),.de(de_out),
            .control(c==0 ? {~vs_out,~hs_out} : 2'b00), .data(rgb[8*c+:8]),.symbol(basic[c]));
        always_ff @(posedge pixel_clk) word_out[c] <= frames<300 ? basic[c] : hdmi[10*c+:10];
    end
"""+s[s.index('    // Both clocks come'):]
p.write_text(s)

p = Path('demo.sv')
s = p.read_text().replace('output wire [3:0] serial','output wire [3:0] serial, output wire [23:0] raw_rgb, output wire raw_hs, raw_vs, raw_de, output wire [29:0] hdmi')
s = s.replace('    hdmi_tx tx(', '    assign {raw_rgb,raw_hs,raw_vs,raw_de} = {rgb,hs,vs,de};\n    hdmi_tx tx(.hdmi(hdmi),')
p.write_text(s)

p = Path('tx.v')
s = p.read_text()
s = s[:s.index('module hdmi_tx_pdiff_submodule_')]+s[s.index('module hdmi_tx_tmds_encoder_submodule_'):]
s = s.replace('module hdmi_tx\n  (input  reset,','module hdmi_tx\n  (output [29:0] hdmi, input  reset,')
i = s.index('  hdmi_tx_pdiff_submodule_')
j = s.index(');',i)+2
s = s[:i]+"""  assign hdmi = q_sig;
"""+s[j:]
s = '\n'.join(l for l in s.splitlines() if 'u_ser.' not in l)
s = s.replace('assign sync_sig = n81;','''reg [59:0] hs_delay,vs_delay;
  always @(posedge clk) begin
      hs_delay <= {hs_delay[58:0], hsync};
      vs_delay <= {vs_delay[58:0], vsync};
  end
  assign sync_sig = ~{vs_delay[59],hs_delay[59]};''')
p.write_text(s)

if sys.argv[1] == "show":
    p = Path("demo.sv")
    p.write_text(p.read_text().replace("tx.u_ser.data_in_reg[29:0]", "hdmi"))
else:
    p = Path('sound.v')
    s = p.read_text().replace("  assign { status[31:2], status[0] } = { 28'h0000000, fault, playing, run };","""  reg [7:0] flags;
  reg [15:0] bad;
  always @(posedge clk) begin
    if(rst || control) begin flags<=0; bad<=0; end
    else begin
      flags<=flags | {pop && used==0, push && used==8, fire && !local_ram && !(poll || take || push),push,take,poll,fire,fire && local_ram && bus[51]};
      if(!fault && fire) bad<=bus[67:52];
    end
  end
  assign {status[31:2],status[0]}={bad,4'd0,flags,fault,playing,run};""")
    assert 'reg [7:0] flags;' in s
    p.write_text(s)

    p = Path('demo.sv')
    s = p.read_text().replace('tx.u_ser.data_in_reg[29:0]', 'hdmi').replace("if (status[3]) rgb=24'hbe133c;","""if (py<20 && px<512) rgb=status[px[8:4]] ? 24'hffdd22 : 24'h352337;
        if (status[3] && py>=20 && py<36 && px<512) rgb=24'hbe133c;""")
    s = s.replace('    hdmi_tx tx(','''    logic [15:0] synth_phase;
    wire idle_tick = !status[2] && synth_phase>=26952;
    always @(posedge clk) synth_phase <= rst || status[2] ? 0 :
        idle_tick ? synth_phase-26952 : synth_phase+48;
    hdmi_tx tx(''').replace('.pcm_fs(sample_valid)', '.pcm_fs(sample_valid || idle_tick)')
    p.write_text(s)

if sys.argv[1] == "status":
    sys.exit(0)


s = Path('demo.sv').read_text()
s = s.replace('reg [31:0] rom [0:511], word_q;', 'reg [31:0] word_q;').replace('initial $readmemh("fw.hex",rom);',mux('fw.hex',16,32,'program_rom','step[8:0]')).replace('rom[step[8:0]]','program_rom')
s = s.replace('reg glyphs [0:32767];','').replace('initial $readmemb("panel.bin",glyphs);',mux('panel.bin',2,1,'glyph_rom','{v[8:2],u[8:1]}')).replace('glyphs[{v[8:2],u[8:1]}]','glyph_rom[0]')
s = s.replace('reg [12:0] step;','').replace('reg [31:0] word_q;', 'reg [12:0] step; reg [31:0] word_q;').replace('wire [9:0] u=x-104, v=y-48;', '').replace('wire [14:0] glyph_rom_addr', 'wire [9:0] u=x-104, v=y-48; wire [14:0] glyph_rom_addr')
Path('demo.sv').write_text(s)

if sys.argv[1] != "tone":
    sys.exit(0)

p = Path("demo.sv")
s = p.read_text().replace('    hdmi_tx tx(','''    logic [15:0] tone_phase;
    wire [15:0] increment = 16'd512 + {5'b0, scene, 8'b0};
    always @(posedge clk)
        if (rst || !status[3]) tone_phase <= 0;
        else if (idle_tick) tone_phase <= tone_phase + increment;
    wire [10:0] ramp = tone_phase[15] ? ~tone_phase[14:4] : tone_phase[14:4];
    wire [15:0] test_tone = {5'b0, ramp} - 16'd1024;
    wire [31:0] output_pair = status[3] && !status[2] ? {test_tone,test_tone} : sample;
    hdmi_tx tx(''').replace('pcm_l({sample[15:0]', 'pcm_l({output_pair[15:0]').replace('pcm_r({sample[31:16]', 'pcm_r({output_pair[31:16]')
p.write_text(s)

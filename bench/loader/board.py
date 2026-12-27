"""Adapt a private copy of the tested recital build to the volatile host port."""
import os
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'hdmi'))
sys.path.insert(0, str(here.parent / 'hdmi/console138k/diagnostic'))
from font import label, pixels
from rom import mux

lm = Path(os.getenv('LM', '../ScreenV/external/LM')).resolve()
out = here.parents[1]/'build/loader'
out.mkdir(exist_ok=True)
os.chdir(out)
base = Path('../music')
for name in ['board.sv','sound.v','tx.v','board.cst','tmds.sv']:
    shutil.copyfile(base/name, name)
for name in ['GW_JTAG.sv', 'gowin_jtag_shim.sv']:
    shutil.copyfile(lm/'target/fpga_common/jtag'/name, name)
shutil.copyfile(here/'loader.sv', 'loader.sv')
s = (base/'gowin.tcl').read_text().replace('{tmds.sv', '{GW_JTAG.sv gowin_jtag_shim.sv loader.sv tmds.sv')
Path('gowin.tcl').write_text(s)
Path('board.sdc').write_text((base/'board.sdc').read_text()+"""
create_clock -name jtag_tck -period 50.000 [get_pins {video_out/instrument/link/tap/u_gw_jtag/tck_pad_i}]
set_clock_groups -asynchronous -group [get_clocks {jtag_tck}] -group [get_clocks {oscillator reference pixel serial}]
""")
s = (base/'demo.sv').read_text()
s = s[:s.index('    // Stream through')] + """
    wire [39:0] reply;
    wire we;
    wire [4:0] addr;
    wire [31:0] data;
    wire recital = reply[7:4]==1;
    wire running = reply[10:8]==4;
    wire [9:0] u=x-104, v=y-48;
    assign command = addr;
    soundv_link link(.clk,.rst,.status(status[3:0]),.reply,.we,.addr,.data);
    sound engine(.clk,.rst,.host_we(we),.host_addr(addr),.host_wdata(data),
                 .status,.sample,.sample_valid);
    // Maintain the HDMI audio stream with zero samples during upload.
    reg [15:0] silence;
    wire mute_tick = !status[2] && silence>=26952;
    always @(posedge clk)
        silence <= rst || status[2] ? 0 : mute_tick ? silence-26952 : silence+48;
""" + s[s.index('    // Peak hold'):]
s = s.replace('.pcm_fs(sample_valid)', '.pcm_fs(sample_valid || mute_tick)')
s = s.replace('if (rst) begin subdivision','if (rst || !running) begin subdivision')
label(0, 1, 'SOUNDV', 3)
label(121, 1, 'JTAG LIVE', 2)
label(10, 16, '01 MINUET IN G', 2)
label(10, 28, '02 MAPLE LEAF RAG', 2)
label(0, 72, 'L', 2)
label(0, 82, 'R', 2)
label(10, 104, '01 LOAD FIRMWARE', 2)
label(10, 116, '02 RAM PLAYER', 2)
Path('panel.bin').write_text('\n'.join(pixels)+'\n')
s = s[:s.index('wire [14:0] glyph_rom_addr')] + """
    wire [6:0] gy = !recital && v>=60 && v<152 ? v[8:2]+88 : v[8:2];
""" + mux('panel.bin',2,1,'glyph_rom','{gy,u[8:1]}')+'\n'+s[s.index('    reg ink;'):]
s = s.replace('wire rag = row>=200;', 'wire rag = recital ? row>=200 : running;')
s = s.replace('active_keys <= key_rom;', 'active_keys <= recital ? key_rom : 0;')
s = s.replace('px<progress','px<(recital ? progress : reply[23:14])')
s = s.replace("if (status[3]) rgb", "if (status[3] || reply[10:8]==5) rgb")
Path('demo.sv').write_text(s)

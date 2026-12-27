"""Generate private copies from the verified show build, preserving its PHY."""
from pathlib import Path
import shutil
import struct
import sys
import os

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'hdmi'))
sys.path.insert(0, str(here.parent / 'hdmi/console138k/diagnostic'))
from font import label, pixels
from rom import mux

os.chdir(here.parents[1] / 'build/music')
base = Path('../console138k-show')
for name in ['board.sv','sound.v','tx.v','board.sdc','board.cst','tmds.sv','gowin.tcl']:
    shutil.copyfile(base / name, name)
label(0, 1, 'SOUNDV', 3)
label(121, 1, 'FM RECITAL', 2)
label(10, 16, '01 MINUET IN G', 2)
label(10, 28, '02 MAPLE LEAF RAG', 2)
label(0, 72, 'L', 2)
label(0, 82, 'R', 2)
Path('panel.bin').write_text('\n'.join(pixels)+'\n')
fw = Path('music.bin').read_bytes()
assert len(fw) <= 8192
words = struct.unpack('<2048I',fw.ljust(8192,b'\0'))
Path('fw.hex').write_text(''.join(f'{w:08x}\n' for w in words))
s = (base/'demo.sv').read_text()
s = s[:s.index('    wire [8:0] program_rom_addr')] + '''
    reg [8:0] warmup;
    always @(posedge clk)
        if (rst) warmup <= 0;
        else if (frame && warmup<360) warmup <= warmup+1'b1;
    wire uploading = step>=1 && step<=4096;
    wire start = step==4097;
    assign command = 0;
    always @(posedge clk) begin
        if (rst || warmup<360) step<=0;
        else if (step<4098) step<=step+1'b1;
    end
''' + mux('fw.hex',16,32,'program_rom','step[10:0]') + '''
    always @(posedge clk) word_q <= program_rom;
    sound engine(.clk(clk),.rst(rst),.host_we(uploading || start),
        .host_addr(uploading ? 5'd16 : 5'd0),
        .host_wdata(uploading ? (step<=2048 ? word_q : 0) : 1),
        .status(status),.sample(sample),.sample_valid(sample_valid));
    wire [9:0] u=x-104, v=y-48;
''' + s[s.index('    // Peak hold'):s.index('    // 256 x')] + mux(
    'panel.bin',2,1,'glyph_rom','{v[8:2],u[8:1]}') + '\n' + s[s.index('    reg ink;'):]
white, black = [], []
x = 4
for key in range(72):
    sharp = key % 12 in (1,3,6,8,10)
    if sharp:
        black.append(f"if (py<230 && px>={x-4} && px<{x+4}) key_color=active_keys[{key}] ? 24'hffb454 : 24'h081424;")
    else:
        white.append(f"if (px>={x} && px<{x+11}) key_color=active_keys[{key}] ? 24'h39e6be : 24'hddebfa;")
        x += 12
panel = (here/'panel.sv').read_text().replace('// KEYS','\n        '.join(white+black))
panel = panel.replace('    wire rag', mux('keys.hex',16,72,'key_rom','row')+'\n    wire rag')
s = s[:s.index('    wire [9:0] row=')] + panel + s[s.index('    assign {raw_rgb'):]
Path('demo.sv').write_text(s)

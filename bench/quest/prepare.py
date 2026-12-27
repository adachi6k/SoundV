"""Generate a private integration tree from the ScreenV Console release."""
from pathlib import Path
import hashlib
import shutil
import sys

src = Path(sys.argv[1]).resolve()
out = Path("build/quest").resolve()
board = out / "fpga/console138k"
board.mkdir(parents=True, exist_ok=True)
for name in ["external", "rtl", "sim"]:
    link = out / name
    if not link.exists():
        link.symlink_to(src / name)
    assert link.resolve() == src / name
shutil.copyfile(src / "Makefile", out / "Makefile")
for f in (src / "fpga/console138k").glob("*"):
    if f.suffix in (".mk", ".tcl", ".sv", ".cst", ".sdc", ".vh", ".patch"):
        shutil.copyfile(f, board / f.name)
for f in ["board.cst", "sound.v", "tx.v", "GW_JTAG.sv", "gowin_jtag_shim.sv", "loader.sv"]:
    base = Path("build/loader") / f
    if f == "board.cst":
        assert base.read_bytes() == (board / f).read_bytes()
    else:
        shutil.copyfile(base, board / f)
assert hashlib.sha256((board / "board.sv").read_bytes()).hexdigest() == "a4dee699cbd192e5ccc4c7bacc05d8d3588bdceb69fbd05e1701f2a130930383"


def edit(file, old, new):
    p = board / file
    s = p.read_text()
    assert s.count(old) == 1, old
    p.write_text(s.replace(old, new))


edit("probe.tcl", "configure_pnr\nset_option -synthesis_tool", """foreach file {GW_JTAG.sv gowin_jtag_shim.sv loader.sv sound.v tx.v} {
    add_file -type verilog $here/$file
}
configure_pnr
set_option -synthesis_tool""")
edit("board.sv", ".clk(cpu_clk), .vclk", ".clk(pixel_clk), .vclk")
edit("board.sdc", next(x for x in (board/"board.sdc").read_text().splitlines() if "-name cpu " in x),
     "create_clock -name jtag_tck -period 50.000 [get_pins {video_out/soc/link/tap/u_gw_jtag/tck_pad_i}]")
edit("board.sdc", "get_clocks {cpu}", "get_clocks {jtag_tck}")
edit("screenv_probe.sv", "output logic [31:0] report_data", """output logic [31:0] report_data,
    output wire [31:0] pcm, output wire pcm_valid""")
edit("screenv_probe.sv", "        return m;", """        m[9] = memory_rule('h10000200, 'hffffff00, 1, 0, lm_region_pkg::MEM_IO);
        return m;""")
edit("screenv_probe.sv", "    wire report_port", Path("bench/quest/port.svh").read_text()+"\n    wire report_port")
edit("screenv_probe.sv", "reset_port || pad_read);", """reset_port || pad_read || audio_port);
        if (local_fire && audio_port && !bus.a.we)
            rd <= addr[4] ? controls : audio_status;""")
edit("board.sv", "    screenv_probe soc (", """    wire [31:0] pcm;
    wire pcm_valid;
    screenv_probe soc (.pcm, .pcm_valid,""")
s = (board / "board.sv").read_text()
edit("board.sv", s[s.index("    wire [9:0] word_out"):s.index("    // Both clocks")], Path("bench/quest/hdmi.svh").read_text())

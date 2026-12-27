"""Generate a simulation-only overlay in SoundV. ScreenV remains read-only."""
from pathlib import Path
import sys

src = Path(sys.argv[1]) / "sim"
out = Path("build/screen")
out.mkdir(parents=True, exist_ok=True)


def adapt(name, edits):
    text = (src / name).read_text()
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError(f"unexpected ScreenV {name} near {old!r}")
        text = text.replace(old, new)
    target = out / name
    if not target.exists() or target.read_text() != text:
        target.write_text(text)


adapt("screenv_sim.sv", [
    ("input logic clk, vclk, eng_clk, reset_request", """input logic clk, vclk, eng_clk, reset_request,
    output logic sound_we, output logic [4:0] sound_addr,
    output logic [31:0] sound_wdata, input logic [31:0] sound_status"""),
    ("        return m;", """        m[6] = memory_rule(32'h10000200, 'hffffff00, 1, 0, lm_region_pkg::MEM_IO);
        return m;"""),
    ("    import \"DPI-C\" function void screenv_report", """    wire audio_write = bus.a.we && (addr == 'h10000200 || addr == 'h10000208 ||
                       addr == 'h1000020c || addr == 'h10000210);
    wire audio_read = !bus.a.we && addr == 'h10000204;
    wire audio = (audio_read || audio_write) && bus.a.be == 4'hf;
    assign sound_we = local_fire && audio && audio_write;
    assign sound_addr = addr[4:0];
    assign sound_wdata = bus.a.wdata;
    import "DPI-C" function void screenv_report"""),
    ("!(ram || report_port);", """!(ram || report_port || audio);
        if (local_fire && audio_read) rd <= sound_status;"""),
])

adapt("video.cpp", [
    ('#include <png.h>', '#include <png.h>\n#include "audio_driver.h"'),
    ("    Vscreenv_sim dut(&ctx);", """    Vscreenv_sim dut(&ctx);
    AudioDriver sound(ctx, directory);
    dut.sound_status = 0;"""),
    ("if (cpu == t) { dut.clk ^= 1; cpu += 10000; }", """if (cpu == t) {
            if (!dut.clk)
                sound.tick(dut.reset_request, dut.sound_we, dut.sound_addr, dut.sound_wdata);
            else dut.sound_status = sound.status();
            dut.clk ^= 1;
            cpu += 10000;
        }"""),
    ("    dut.final();", "    dut.final();\n    sound.finish();"),
])

adapt("demo.c", [
    ("int main(void) {", '#include "audio_host.h"\nint main(void) {\n    audio_boot();'),
    ("++frame) draw(frame);", "++frame) { draw(frame); audio_frame(frame); }"),
])

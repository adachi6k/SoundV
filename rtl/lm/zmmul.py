"""Generate private build inputs from the selected LM checkout. Never edit the LM tree."""
import pathlib
import re
import sys

src, out = map(pathlib.Path, sys.argv[1:3])
embedded = out.name == "small4e"
variant = "small4" if embedded else out.name
files = {}


def edit(name, first, replacement, stop=None):
    """Replace a unique anchor or the region up to a second anchor."""
    if name not in files:
        files[name] = (src / name).read_text()
    text = files[name]
    if text.count(first) != 1 or (stop and text.count(stop) != 1):
        raise RuntimeError(f"unexpected LM source in {name} near {first}")
    start = text.index(first)
    end = text.index(stop, start) if stop else start + len(first)
    files[name] = text[:start] + replacement + text[end:]


if variant == "public":
    for op in ("div", "divu", "rem", "remu"):
        edit("rvdasm.sv", f': t_div_inst("{op}");', ": t_udef;")
    # The synthesis path ignores mnemonic labels. Give slang fixed-width arguments.
    files["rvdasm.sv"] = files["rvdasm.sv"].replace("input string ", "input logic [127:0] ")
    # Partition the wide casez before synthesis. All patterns specify an
    # exact opcode, so preserving source order within each group is sufficient.
    decoder = files["rvdasm.sv"]
    start = decoder.index("        casez (icode[31:0])")
    end = decoder.index("        endcase // casez (icode[31:0])", start)
    groups = {}
    for line in decoder[start:end].splitlines()[1:]:
        line = line.split("//")[0].strip()
        if not line or line == "default : t_udef;":
            continue
        match = re.fullmatch(r"32'b[01?]{25}([01]{7}) +: (.*);", line)
        if not match:
            raise ValueError(f"unexpected public LM decode pattern: {line}")
        groups.setdefault(match[1], []).append(line)
    cases = ["        case (icode[6:0])"]
    for opcode, rows in groups.items():
        if all(row.endswith(": t_udef;") for row in rows):
            continue
        cases.extend([f"7'b{opcode}: casez (icode[31:0])", *rows,
                      "default: t_udef;", "endcase"])
    cases.append("default: t_udef;")
    files["rvdasm.sv"] = decoder[:start] + "\n".join(cases) + "\n" + decoder[end:]
else:
    edit("rvdasm_synth.sv", ": t_div_inst;", ": t_udef;")
edit("csr.sv", "32'h40001100", "32'h40000100")

if variant in ("wb", "small", "small4"):
    # With the 9K LSU and always-granted synchronous RAM the load returns
    # at CM. Use that result directly, before the legacy staging register.
    edit("LM.sv", "    assign wb_ldwren  =", """
    assign wb_ldwren = cm_ld_commit && mm_lddone;
    assign wb_lddst = mm_lddst;
    assign wb_lddata = mm_lddata;
    function automatic logic wb_load_matches(input logic [4:0] reg_idx);
        return wb_ldwren && reg_idx == wb_lddst;
    endfunction
""", "    assign id_rs1_wb_load_match =")

if variant in ("fetch", "fetch4", "small", "small4", "dual4"):
    edit("ifu.sv", "ia_accepted & (ras_count != '0) & ras_ret_hit;", "1'b0;")
    depth = 4 if variant.endswith("4") else 2
    for key, size in (("SKID_DEPTH", depth), ("OUTSTANDING_W", depth.bit_length())):
        edit("ifu.sv", f"{key} = ENABLE_SV32 ? 2 : 4;", f"{key} = {size};")
    # A new request may coincide with the preceding response. Keep the
    # original PC and generation even when a redirect kills the response.
    edit("ifu.sv", "    if_meta_t if_skid_meta;", """
    always_ff @(posedge clk) begin
        if_rsp_meta_vld <= !rst && ireq_accepted;
        if (ireq_accepted) if_rsp_meta <= if_req_meta;
    end
    assign if_rsp_meta_wrrdy = 1'b1;
""", "    // Instruction-buffer payload:")

if variant in ("minimalcsr", "small", "small4", "dual4"):
    # M-only, synchronous traps. Reject omitted CSRs instead of returning
    # misleading values for timer/counter and debug reads.
    edit("LM.sv", "    assign ex_csr_unknown =", """
    always_comb begin
        case (ex_bop[11:0])
            12'h300, 12'h301, 12'h304, 12'h305,
            12'h340, 12'h341, 12'h342, 12'h343, 12'h344,
            12'hF11, 12'hF12, 12'hF13, 12'hF14, 12'hF15:
                ex_csr_unknown = 1'b0;
            default: ex_csr_unknown = ex_csinst;
        endcase
    end
""", "    lmdffe #(.WIDTH(1))  reg_mm_ilinst")
    edit("csr.sv", "    // 0x320: mcountinhibit", """
    assign mtime_stop = 1'b0;
    assign csr_dcsr_ebreakm = 1'b0;
    assign csr_dcsr_ebreaku = 1'b0;
    assign csr_dcsr_ebreaks = 1'b0;
    assign csr_dcsr_step = 1'b0;
    assign dcsr_prv = PRIV_M;
    wire [31:0] csr_mhartid = 0;
    wire [31:0] csr_dpc = 0;
    wire [63:0] csr_minstret = 0;
""", "    // CSR Read Selector")
    edit("csr.sv", "            12'h320: csrrdata", "", "            12'h340: csrrdata")
    edit("csr.sv", "            12'h7B0: csrrdata", "", "            12'hF11: csrrdata")

if embedded:
    edit("csr.sv", "32'h40000100", "32'h40000010")
    # Check the original fields before narrowing. Immediate fields must
    # retain all bits (including CSR zimm, branch offsets and shamt).
    edit("rvdasm_synth.sv", "        case (opcode)", """
        if (upper_gpr) t_udef;
        else case (opcode)""")
    edit("rvdasm_synth.sv", "    always @* begin", """
    logic upper_gpr;
    always_comb begin
        case (opcode)
            7'h33: upper_gpr = icode[11] | icode[19] | icode[24];
            7'h13, 7'h03, 7'h67: upper_gpr = icode[11] | icode[19];
            7'h23, 7'h63: upper_gpr = icode[19] | icode[24];
            7'h37, 7'h17, 7'h6f: upper_gpr = icode[11];
            7'h73: upper_gpr = funct3 != 0 && (icode[11] || (!funct3[2] && icode[19]));
            default: upper_gpr = 0;
        endcase
    end
    always @* begin""")
    edit("rvdasm_synth.sv", "    end\n\n    task decode_op;", """
        d.rd[4] = 0;
        d.rs1[4] = 0;
        d.rs2[4] = 0;
    end

    task decode_op;""")
    edit("rvt.sv", "logic [31:1] rvt;", "logic [15:1] rvt;")
    edit("rvt.sv", "index < 32;", "index < 16;")
    for reg in ("rd", "rs1", "rs2"):
        edit("rvt.sv", f"rvt[{reg}]", f"rvt[{reg}[3:0]]")
    edit("rvt.sv", "rvt[31:1] === nn_expected_owners[31:1]",
         "rvt[15:1] === nn_expected_owners[15:1]")

for name, text in files.items():
    path = out / name
    content = f"// SoundV {out.name} experiment, modified from LM\n" + text
    if not path.exists() or path.read_text() != content:
        path.write_text(content)

# Emit only explicit replacements so stale build outputs cannot enter a run.
here = pathlib.Path(__file__).resolve().parent
print("dvu.sv", here / "no_div.sv")
if variant in ("wb", "small", "small4"):
    print("rf_2r2w_multiport.sv", here / "rf_2r1w.sv")
for name in files:
    print(name, out / name)

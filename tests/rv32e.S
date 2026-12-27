# Assembled as I so reserved E register encodings can be tested explicitly.
.section .init,"ax"
.global _start
.macro reserved insn:vararg
    li s0, 0
    la s1, 1f
1:  \insn
    beqz s0, fail
.endm

_start:
    la t0, trap
    csrw mtvec, t0
    csrr t0, misa
    li t1, 0x40000010
    bne t0, t1, fail
    li a5, 7
    li a0, 0x80003000
    sw a5, 16(a0)
    reserved addi x31, zero, 9
    reserved add a5, x16, a5
    reserved mul a5, a5, x31
    reserved lw x31, 16(a0)
    reserved sw x16, 16(a0)
    reserved beq a5, x31, fail
    reserved jalr zero, 0(x16)
    reserved csrw mscratch, x16
    reserved csrr x31, mscratch
    reserved div a5, a5, a5
    li t0, 7
    bne a5, t0, fail
    lw t1, 16(a0)
    bne t1, t0, fail

    # zimm, shamt and offsets must not be interpreted as high GPRs.
    csrwi mscratch, 31
    csrr t0, mscratch
    li t1, 31
    bne t0, t1, fail
    slli a5, a5, 31
    li t0, 0x80000000
    bne a5, t0, fail
    li a2, 1
    j report
trap:
    csrr t0, mcause
    li t1, 2
    bne t0, t1, fail
    csrr t0, mepc
    bne t0, s1, fail
    addi t0, t0, 4
    csrw mepc, t0
    li s0, 1
    mret
fail:
    li a2, 0
report:
    li t0, 0x10000000
    sw a2, 0(t0)
    j .

# Intentionally use full M encodings to check all four illegal operations.
.section .init,"ax"
.global _start
_start:
    li s0, 0
    la t0, trap
    csrw mtvec, t0
    csrr t0, misa
    li t1, 0x40000100
    bne t0, t1, fail

    li a0, -3
    li a1, 7
    mul t0, a0, a1
    li t1, -21
    bne t0, t1, fail
    mulh t0, a0, a1
    li t1, -1
    bne t0, t1, fail
    mulhsu t0, a0, a1
    bne t0, t1, fail
    mulhu t0, a0, a1
    li t1, 6
    bne t0, t1, fail

    li s1, 123
    la s2, first
first:
    div s1, a0, a1
    divu s1, a0, a1
    rem s1, a0, a1
    remu s1, a0, a1
    li t0, 4
    bne s0, t0, fail
    li t0, 123
    bne s1, t0, fail
    li a2, 1
    j report

trap:
    csrr t0, mcause
    li t1, 2
    bne t0, t1, fail
    csrr t0, mepc
    bne t0, s2, fail
    addi s0, s0, 1
    addi s2, s2, 4
    csrw mepc, s2
    mret
fail:
    li a2, 0
report:
    li t0, 0x10000000
    sw a2, 0(t0)
    j .

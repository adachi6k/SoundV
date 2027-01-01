# Report arithmetic through the audio FIFO, with no debug interface.
.section .init,"ax"
.global _start
_start:
    li a0, -3
    li a1, 7
    mul a2, a0, a1
    li t0, -21
    bne a2, t0, fail
    mulh t1, a0, a1
    li t0, -1
    bne t1, t0, fail
    mulhsu t1, a0, a1
    bne t1, t0, fail
    mulhu t1, a0, a1
    li t0, 6
    bne t1, t0, fail

#ifdef RAM32
    li a3, 0x80007ff8
#else
    li a3, 0x80002000
#endif
    sw a2, 4(a3)
    lw t1, 4(a3)
    bne t1, a2, fail
    sb zero, 5(a3)
    lw t1, 4(a3)
    li t0, 0xffff00eb
    bne t1, t0, fail
    sh a2, 4(a3)
    lw t1, 4(a3)
    bne t1, a2, fail
    li a4, 1
#ifdef SMALL_DSP
    .insn r 0x33, 4, 0x10, t0, a4, a3     # sh2add
    lw t1, 0(t0)
    bne t1, a2, fail
    .insn r 0x2f, 2, 0x68, t1, a4, a3     # lxsw, index in rs1
    .insn r 0x33, 5, 7, a5, t1, a4        # czero.eqz
    bne a5, a2, fail
    li t0, 0x4000c000
    li t1, 0x40004000
    .insn r 0x3b, 7, 0x40, t2, t0, t1     # pmulh.h
    li t3, 0x1000f000
    bne t2, t3, fail
    .insn r 0x3b, 0, 0x40, t2, t2, t2     # padd.h
    .insn i 0x1b, 4, t2, t2, -2031        # psrli.h 1
    li t3, 0x10007000
    bne t2, t3, fail
    csrwi 0x019, 0
    .insn i 0x1b, 4, t2, t2, -465         # sati width 16
    csrr t3, 0x01f
    bne t3, a4, fail
    .insn r 0x33, 4, 4, a2, a5, t2        # pack
#else
    lw a2, 4(a3)
    slli a2, a2, 16
    srli a2, a2, 16
    li t0, 0x7fff0000
    or a2, a2, t0
#endif
    li t0, 0x10000000
poll:
    lw t1, 0(t0)
    andi t1, t1, 1
    bnez t1, poll
    sw a2, 8(t0)
    j poll
fail:
    j fail

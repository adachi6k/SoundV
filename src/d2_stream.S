.file "d2_stream.S"
// RV32 Small DSP. This is the non-returning firmware task, entered once
// after reset. C calls save all live caller-saved registers. No gp/tp use.
// s0 state, s1 sine, s2 waves, s3 I/O, s4 countdown, s5 delay index,
// s6 effect lane, s7 effects sum, s8 noise, s9..s11 envelope coefficients.
#ifdef D2_TRAP_TEST
#include "../tests/d2_context.inc"
#endif

.macro pm d,x,y
    .insn r 0x3b,7,0x40,\d,\x,\y
.endm
.macro pa d,x,y
    .insn r 0x3b,0,0x40,\d,\x,\y
.endm

// Zilx draft 0.9: index in rs1, base in rs2. In the comparison
// build the destination doubles as the temporary address register.
.macro byte_at d,base,index
#ifdef D2_NO_INDEX
    add \d,\base,\index
    lb \d,0(\d)
#else
    .insn r 0x2f,0,0x68,\d,\index,\base
#endif
.endm
.macro wave_at d,index
#ifdef D2_NO_INDEX
    sh2add \d,\index,s2
    lw \d,0(\d)
#else
    .insn r 0x2f,2,0x68,\d,\index,s2
#endif
.endm

.section .text
.globl d2_stream
.type d2_stream,@function
d2_stream:
    mv s0,a0
    addi s1,a1,384
    li s2,4224
    add s2,s2,a1
    li s3,0x10000000
#ifdef D2_MULTI
    li s4,-65536 // Stopped, distinct from all paused 16-bit periods.
#else
    li s4,-4096 // Stopped. Paused counts are in [-4022, -1].
#endif
    li s5,0
    mv s6,a2
    li s7,0
    li s8,137
    li s9,0xfffcfffc
    li s10,0xfff8fff8
    li s11,0xfff0fff0
    addi sp,sp,-32
    sw a2,0(sp)
    addi t0,a2,96
    sw t0,4(sp)
    li t1,1664525
    li t2,1013904223
    sw t1,8(sp)
    sw t2,12(sp)
    // Keep the four drum end pointers out of the inner loop.
    li t0,11192
    li t1,15592
    li t2,17208
    li t3,25624
    add t0,t0,a1
    add t1,t1,a1
    add t2,t2,a1
    add t3,t3,a1
    sw t0,16(sp)
    sw t1,20(sp)
    sw t2,24(sp)
    sw t3,28(sp)
    // Gains 1..4 live in caller-saved registers until a command or row.
    li t4,0
    li t5,0
    li t6,0
    li ra,0
    j .Lpoll

.Lcommand:
    andi a1,a0,1
    bnez a1,.Lpoll
    lw a1,4(s3)
    j .Lcontrol
.Lrow:
    li a1,0
.Lcontrol:
    mv a0,s4
    sw t4,68(s0)
    sw t5,72(s0)
    sw t6,76(s0)
    sw ra,80(s0)
#ifdef D2_TRAP_TEST
    save_c_context
#endif
    call d2_control
#ifdef D2_TRAP_TEST
    check_c_context
#endif
    lw t4,68(s0)
    lw t5,72(s0)
    lw t6,76(s0)
    lw ra,80(s0)
    mv s4,a0
    bltz s4,.Lsilent
    addi s4,s4,-1
    j .Lframe
.Lslow:
    beqz s4,.Lrow
.Lsilent:
    li a0,0
    li a1,0
    j .Leffect
.Lpoll:
    lw a0,0(s3)
    addi t0,s4,-1
    bnez a0,.Lcommand
    bltz t0,.Lslow
    mv s4,t0
.Lframe:

    // Lead modulation. Interleave phase updates of the two detuned
    // copies with the three dependent sine reads.
    lw a0,0(s0)
    lw a1,32(s0)
    lw a2,64(s0)
    lw a3,24(s0)
    lw a4,56(s0)
    add a0,a0,a1
    sh1add t0,a0,a0
    srli t0,t0,24
    byte_at t0,s1,t0
    srli t1,a0,23
    srli t2,a0,24
    add a3,a3,a4
    srai t0,t0,2
    add t1,t1,t0
    andi t1,t1,255
    byte_at t1,s1,t1
    lw a5,28(s0)
    lw a6,60(s0)
    sw a3,24(s0)
    srai t0,t1,2
    add t2,t2,t0
    andi t2,t2,255
    byte_at t2,s1,t2
    srli t3,a2,16
    add a5,a5,a6
    sw a0,0(s0)
    add t1,t1,t2
    mul t1,t1,t3
    sw a5,28(s0)
    srli a3,a3,25
    srli a5,a5,25
    slli t1,t1,7
    addi a5,a5,256
    add a0,a0,t1
    srli a0,a0,25
    wave_at a0,a0
    wave_at a3,a3
    wave_at a5,a5
    pm a0,a0,a2
    .insn i 0x1b,4,a1,a2,-2030
    pm t0,a2,s9
    .insn i 0x1b,4,a4,t5,-2031
    pm a3,a3,a1
    pa t0,t0,a2
    pm a5,a5,a4
    sw t0,64(s0)
    pa a0,a0,a3
    pa a0,a0,a5

    // a0 is the running stereo sum. Identical arithmetic
    // in both schedules, including the per-voice envelope update.
.macro voice n,coef
    lw a1,4*\n(s0)
    lw a2,32+4*\n(s0)
    lw a3,64+4*\n(s0)
    add a1,a1,a2
    srli a2,a1,25
    addi a2,a2,128*\n
    wave_at a2,a2
    pm a2,a2,a3
    pa a0,a0,a2
    pm a4,a3,\coef
    pa a3,a3,a4
    sw a1,4*\n(s0)
    sw a3,64+4*\n(s0)
.endm
.macro cached n,c,g
    lw a1,4*\n(s0)
    lw a2,32+4*\n(s0)
    add a1,a1,a2
    srli a2,a1,25
    addi a2,a2,128*\n
    wave_at a2,a2
    pm a2,a2,\g
    pa a0,a0,a2
    pm a4,\g,\c
    pa \g,\g,a4
    sw a1,4*\n(s0)
.endm
.macro color dst,p,g,n
#ifdef SOUNDV_STANDARD
    // Modulator ratios for answer, bass, arp and the two chord tones.
    .if \n == 2 || \n == 3
    sh1add \dst,\p,\p
    srli \dst,\dst,24
    .elseif \n == 4
    srli \dst,\p,24
    .else
    srli \dst,\p,23
    andi \dst,\dst,255
    .endif
    byte_at \dst,s1,\dst
    srli t3,\g,16
    mul \dst,\dst,t3
    .if \n == 2
    slli \dst,\dst,8
    .elseif \n == 5
    slli \dst,\dst,6
    .else
    slli \dst,\dst,7
    .endif
    add \dst,\dst,\p
    srli \dst,\dst,25
#else
    srli \dst,\p,25
#endif
.endm
.macro pair i,j,ci,cj,gi,gj
#ifdef D2_SERIAL
    cached \i,\ci,\gi
    cached \j,\cj,\gj
#else
    lw a1,4*\i(s0)
    lw a2,32+4*\i(s0)
    lw a5,4*\j(s0)
    lw a6,32+4*\j(s0)
    pm a4,\gi,\ci
    add a1,a1,a2
    color a2,a1,\gi,\i
    add a5,a5,a6
    addi a2,a2,128*\i
    color a6,a5,\gj,\j
    wave_at a2,a2
    addi a6,a6,128*\j
    pm t0,\gj,\cj
    wave_at a6,a6
    pm a2,a2,\gi
    pa \gi,\gi,a4
    sw a1,4*\i(s0)
    pm a6,a6,\gj
    pa a0,a0,a2
    sw a5,4*\j(s0)
    pa \gj,\gj,t0
    pa a0,a0,a6
#endif
.endm
    pair 1,2,s10,s11,t4,t5
    pair 3,4,s11,s10,t6,ra
#ifdef D2_TRAP_TEST
    trap_probe
#endif
#ifdef D2_SERIAL
    voice 5,s10
    sh1add t0,s5,s0
#else
    lw a1,20(s0)
    lw a2,52(s0)
    lw a3,84(s0)
#ifndef SOUNDV_STANDARD
    sh1add t0,s5,s0
#endif
    add a1,a1,a2
    color a2,a1,a3,5
    pm a4,a3,s10
    addi a2,a2,640
    wave_at a2,a2
    sw a1,20(s0)
    pa a4,a3,a4
    pm a2,a2,a3
    sw a4,84(s0)
    pa a0,a0,a2
#endif

    // Delay, stereo width and four half-rate drum cursors.
#ifdef SOUNDV_STANDARD
    slli a1,a0,16
    srai a0,a0,16
    srai a1,a1,16
#else
    lh t1,104(t0)
    slli a1,a0,16
    srai a0,a0,16
    srai a1,a1,16
    addi s5,s5,1
    add t2,a0,a1
    addi t3,s5,-768
    srai t2,t2,1
    .insn r 0x33,5,7,s5,s5,t3
    sh t2,104(t0)
    srai t2,t1,3
    srai t1,t1,2
    add a1,a1,t2
    add a0,a0,t1
#endif
    sub t2,a1,a0
    sh1add t2,t2,t2
    lw a2,88(s0)
    lw a3,92(s0)
    srai t2,t2,4
    sub t0,a0,t2
    add a0,a1,t2
    mv a1,t0
    lw a4,96(s0)
    lw a5,100(s0)
    lw t2,16(sp)
    lw t3,20(sp)
    lw a6,24(sp)
    lw a7,28(sp)

.macro drum reg,offset,end,weight
    beqz \reg,1f
    srai t0,\reg,1
    byte_at t0,\end,t0
    addi \reg,\reg,1
    li t1,\weight
    sw \reg,\offset(s0)
    mul \reg,t0,t1
1:
.endm
    drum a2,88,t2,76
    drum a3,92,t3,68
    drum a4,96,a6,20
    drum a5,100,a7,21
    add a2,a2,a3
    add a4,a4,a5
    add a0,a0,a2
    add a1,a1,a2
    sh1add a2,a4,a4
    add a0,a0,a4
    srai a2,a2,2
    add a1,a1,a2

#ifdef D2_SCENES
    sw t4,68(s0)
    sw t5,72(s0)
    sw t6,76(s0)
    sw ra,80(s0)
    call d2_scale
    lw t4,68(s0)
    lw t5,72(s0)
    lw t6,76(s0)
    lw ra,80(s0)
#endif
    // One effect lane per frame. Use the patch and lane layout
    // checked by the C control path.
.Leffect:
    lw a2,8(s6)
    lw t0,8(sp)
    lw t1,12(sp)
    lw a3,20(s6)
    beqz a2,.Lnext
    mul t0,s8,t0
    lw t2,4(s6)
    lw t3,0(s6)
    lw a5,12(s6)
    add s8,t0,t1
    lbu a6,16(a3)
    add t3,t3,t2
#ifdef SOUNDV_STANDARD
    lbu a4,12(a3)
    addi a4,a4,-3
    bnez a4,2f
    lhu a4,0(a3)
    sub a4,a4,a2
    li a7,768
    bgeu a4,a7,2f
    sub a7,a7,a4
    slli a7,a7,16
    add t3,t3,a7
2:
#endif
#ifndef SOUNDV_STANDARD
    lw a7,8(a3)
#endif
    srli t0,s8,24
    sw t3,0(s6)
    addi t0,t0,-128
    srli t3,t3,24
    sub t0,t0,a5
    byte_at t3,s1,t3
#ifdef SOUNDV_STANDARD
    mv a7,t0
#endif
    sra t0,t0,a6
#ifdef SOUNDV_STANDARD
    // Reuse the unfiltered difference for the first 16 ms of lane 3.
    // Other lanes leave a negative sentinel in a4.
    li t1,192
    bgeu a4,t1,3f
    sub a7,a7,t0
    srai a7,a7,1
    add t0,t0,a7
3:
    lw a7,8(a3)
#endif
    lw t1,4(a3)
    add t2,t2,a7
    lbu a6,14(a3)
    add t0,t0,a5
    lbu a7,15(a3)
    addi a2,a2,-1
    mul t1,a2,t1
    mul t3,t3,a6
    lw a4,16(s6)
    mul a7,t0,a7
    srli t1,t1,10
    sw t0,12(s6)
    sub s7,s7,a4
    add t3,t3,a7
    mul t3,t3,t1
    sw a2,8(s6)
    sw t2,4(s6)
    srai t3,t3,14
    sw t3,16(s6)
    add s7,s7,t3
.Lnext:
    lw t0,4(sp)
    sh2add a0,a0,a0
    sh2add a1,a1,a1
    addi s6,s6,24
    srai t1,s7,3
    bne s6,t0,1f
    lw s6,0(sp)
1:
    sub t1,s7,t1
    sh2add t1,t1,t1
    srai a0,a0,3
    srai a1,a1,3
    srai t1,t1,3
    add a0,a0,t1
    add a1,a1,t1
#ifdef SOUNDV_STANDARD
    sw t4,68(s0)
    sw t5,72(s0)
    sw t6,76(s0)
    sw ra,80(s0)
    call d2_room
    lw t4,68(s0)
    lw t5,72(s0)
    lw t6,76(s0)
    lw ra,80(s0)
#endif
    .insn i 0x1b,4,a0,a0,-465
    .insn i 0x1b,4,a1,a1,-465
    .insn r 0x33,4,4,a0,a0,a1
    sw a0,8(s3)
    j .Lpoll
.size d2_stream,.-d2_stream

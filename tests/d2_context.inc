// Instrumented build only. Check the C call boundary and force a machine
// trap with live packed accumulators. Small DSP ties external IRQs low.
.option arch,+zicsr
.macro save_c_context
    andi t0,sp,15
    bnez t0,.Lbad
    addi sp,sp,-80
    .irp r,8,9,18,19,20,21,22,23,24,25,26,27
        sw x\r,4*(\r-8)(sp)
    .endr
.endm
.macro check_c_context
    .irp r,8,9,18,19,20,21,22,23,24,25,26,27
        lw t0,4*(\r-8)(sp)
        bne t0,x\r,.Lbad
    .endr
    addi sp,sp,80
.endm

.macro trap_probe
    li a1,4021
    bne s4,a1,9f
    la a1,.Lhandler
    csrw mtvec,a1
    csrwi 0x019,1
    addi sp,sp,-128
    sw zero,0(sp)
    li a1,0
    .irp n,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31
        sw x\n,4*\n(sp)
    .endr
    ecall
    // Use the known sentinel in a1 before reusing it as scratch.
    bnez a1,.Lbad
    li a1,0
    .irp n,1,2,3,4,5,6,7,8,9,10,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31
        lw a1,4*\n(sp)
        bne a1,x\n,.Lbad
    .endr
    lw a1,0(sp)
    beqz a1,.Lbad
    csrr a1,0x019
    beqz a1,.Lbad
    addi sp,sp,128
9:
.endm

.section .text
.balign 4
.Lhandler:
    addi sp,sp,-128
    .irp n,1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31
        sw x\n,4*\n(sp)
        li x\n,-1
    .endr
    csrr t0,mcause
    li t1,11
    bne t0,t1,.Lbad
    sw t0,128(sp)
    csrr t0,mepc
    addi t0,t0,4
    csrw mepc,t0
    csrrw t0,0x019,zero
    csrw 0x019,t0
    .irp n,1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31
        lw x\n,4*\n(sp)
    .endr
    addi sp,sp,128
    mret
.Lbad:
    j .Lbad

# Run from RAM, with no stack. Overwrite the entry point only after leaving it.
.section .text
.global _start
_start:
    li s0, 0x10000000
    li s1, 0x80000000
    li s2, 0x12345678
    li s3, 4
    li s4, 0x01010101
    li s5, RAM_KIB * 512 - 4
    li s6, RAM_KIB * 512
    j next
report:
    lw t0, 0(s1)
1:  lw t1, 0(s0)
    andi t1, t1, 1
    bnez t1, 1b
    sw t0, 8(s0)
    ret
next:
    sw s2, 0(s1)
    call report
    li t2, 0xa1
    sb t2, 0(s1)
    call report
    li t2, 0xb2
    sb t2, 1(s1)
    call report
    li t2, 0xc3
    sb t2, 2(s1)
    call report
    li t2, 0xd4
    sb t2, 3(s1)
    call report
    li t2, 0x5aa5
    sh t2, 0(s1)
    call report
    li t2, 0x96e1
    sh t2, 2(s1)
    call report
    sw s2, 0(s1)
    add s2, s2, s4
    # Check the first and last word of each half.
    add s1, s1, s5
    sub s5, s6, s5
    addi s3, s3, -1
    bnez s3, next
    li s1, 0x80000000
    call report
    li s1, 0x80000000 + RAM_KIB * 512 - 4
    call report
    addi s1, s1, 4
    call report
    li s1, 0x80000000 + RAM_KIB * 1024 - 4
    call report
2:  j 2b

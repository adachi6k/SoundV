.file "start.S"
.section .init,"ax"
.global _start
_start:
#ifdef SV_STACK_TOP
  li sp, SV_STACK_TOP
#else
  li sp, 0x80004000
#endif
#ifdef SV_CLEAR_BSS
  # CONTROL restarts the CPU without clearing RAM. Leave the bank intact.
  la t0, __bss_start
  la t1, __bss_end
  bgeu t0, t1, 2f
1:
  sw zero, 0(t0)
  addi t0, t0, 4
  bltu t0, t1, 1b
2:
#endif
  tail start

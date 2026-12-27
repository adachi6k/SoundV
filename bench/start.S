.section .init,"ax"
.global _start
_start:
  li sp, 0x80004000
  tail start

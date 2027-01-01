ENTRY(_start)
MEMORY {
  ram (rwx) : ORIGIN = 0x80000000, LENGTH = 6144
  samples (r) : ORIGIN = ORIGIN(ram) + LENGTH(ram), LENGTH = 25624
}
bank = 0x80001800;
SECTIONS {
 .text : { *(.init) *(.text*) } > ram
 .rodata : { *(.rodata*) *(.srodata*) } > ram
 .data : { *(.data*) *(.sdata*) } > ram
 .bss (NOLOAD) : {
   . = ALIGN(4);
   __bss_start = .;
   *(.bss*) *(.sbss*) *(COMMON)
   . = ALIGN(4);
   __bss_end = .;
 } > ram
 ASSERT(__bss_end <= bank, "D2 engine overlaps bank")
  .soundbank : { *(.soundbank) } > samples
}

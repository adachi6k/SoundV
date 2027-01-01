ENTRY(_start)
MEMORY {
  ram (rwx) : ORIGIN = 0x80000000, LENGTH = 4K
  samples (r) : ORIGIN = ORIGIN(ram) + LENGTH(ram), LENGTH = 10048
}
SECTIONS {
  .text : { *(.init) *(.text*) } > ram
  .rodata : { *(.rodata*) } > ram
  .data : { *(.data*) *(.sdata*) } > ram
  .bss (NOLOAD) : {
    . = ALIGN(4);
    __bss_start = .;
    *(.bss*) *(.sbss*) *(COMMON)
    . = ALIGN(4);
    __bss_end = .;
  } > ram
  .soundbank : { *(.soundbank) } > samples
}

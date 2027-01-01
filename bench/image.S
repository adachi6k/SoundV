// Link the already validated bank alongside the original firmware sources.
.section .soundbank,"a",@progbits
#if GENERATION == 1
.incbin "build/game/game.bin",4096,10048
#elif GENERATION == 2
.incbin "build/d2/audio.bin",6144,25624
#else
#error Unknown SoundV generation
#endif

// Non-allocated ELF note. Type 1 binds the generation to its ISA contract.
.section .note.soundv,"",@note
.balign 4
.long 7, 12, 1
.asciz "SoundV"
.balign 4
.long GENERATION, RAM_BYTES, RAM_CRC

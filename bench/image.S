// Link the already validated bank alongside the original firmware sources.
.section .soundbank,"a",@progbits
#if GENERATION == 1
.incbin "build/game/game.bin",4096,10048
#elif GENERATION == 2
.incbin "build/d2/audio.bin",6144,25624
#elif GENERATION == 3
.incbin "build/d2/multi.bin",6144,25624
#elif defined(SOUNDV_CUSTOM_BANK)
.incbin "build/custom/reference.bin",6144,25624
#elif defined(SOUNDV_STANDARD)
.incbin "build/standard/packed.bank",0,25624
#elif GENERATION == 4
.incbin "build/d2/scene.bin",6144,25624
#else
#error Unknown SoundV generation
#endif

// Non-allocated ELF note. Type 1 describes the audio ABI, RAM and CRC.
.section .note.soundv,"",@note
.balign 4
.long 7, 12, 1
.asciz "SoundV"
.balign 4
.long GENERATION, RAM_BYTES, RAM_CRC

#if GENERATION == 2 || GENERATION == 3 || GENERATION == 4
// LM ISA supplement. The descriptor excludes alignment padding.
.section .note.lm.isa,"",@note
.balign 4
.long 3, .Lend - .Ldesc, 1
.asciz "LM"
.balign 4
.Ldesc:
.long 1
.asciz "zicond@1.0"
.asciz "zilx@0.9:lxsb"
.asciz "zilx@0.9:lxsw"
.asciz "p@0.61:padd.h"
.asciz "p@0.61:pmulh.h"
.asciz "p@0.61:psrli.h"
.asciz "p@0.61:sati"
.asciz "p@0.61:pack"
.Lend:
.balign 4
#endif

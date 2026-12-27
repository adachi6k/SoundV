#ifndef SOUNDV_SYNTH_H
#define SOUNDV_SYNTH_H
#include <stdint.h>

// Diagnostic sources, 48 kHz. A disabled source holds its phase.
enum { PCM8 = 1, PSG = 2, FM = 4, ADPCM = 8, EFFECT = 16 };
void synth_init(void);
uint32_t synth_frame(unsigned mode);
#endif

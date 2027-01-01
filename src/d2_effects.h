// Each lane runs at 12 kHz, staggered over 48 kHz frames.
// lane, priority, duration (ms), frequency (Hz), sweep, tone, noise, filter
typedef struct {
  unsigned short ticks, pitch;
  unsigned scale;
  int delta;
  unsigned char lane, priority, tone, noise, filter;
} Patch;
#define P(l, p, d, a, z, t, n, f)                                              \
  {                                                                            \
    12 * d, a, 16777216u / (12 * d),                                           \
        (int)(((double)(z - a) * 357913.941333) / (12 * d)), l, p, t, n, f     \
  }
static const Patch patches[] = {
    P(0, 0, 1, 0, 0, 0, 0, 1),
    P(0, 2, 74, 1090, 180, 19, 15, 1),                // fire
    P(1, 4, 213, 255, 1060, 38, 7, 2),                // jump
    P(1, 2, 94, 152, 48, 38, 47, 2),                  // landing
    P(1, 1, 47, 212, 120, 13, 29, 2),                 // foot
    P(2, 5, 290, 760, 2090, 39, 55, 1),               // missile
    P(0, 1, 50, 1920, 800, 13, 25, 1),                // impact
    P(1, 6, 262, 417, 55, 54, 58, 2),                 // hurt
    P(3, 3, 375, 137, 35, 54, 120, 2),                // drone
    P(3, 6, 1190, 96, 25, 49, 126, 3),                // boss
    P(1, 7, 211, 1175, 1175, 42, 0, 2),               // mail
    P(1, 7, 125, 392, 290, 29, 42, 2),                // post
    P(1, 7, 235, 880, 880, 44, 0, 1),                 // confirmation
    P(1, 7, 169, 587, 587, 43, 0, 1),                 // start
    P(1, 7, 198, 990, 590, 40, 0, 1),                 // pause
    P(1, 7, 185, 590, 990, 40, 0, 1),                 // resume
    P(1, 7, 595, 390, 69, 45, 19, 2),                 // lost
    P(1, 7, 200, 1397, 1397, 36, 0, 1),               // chime
    P(2, 6, 335, 330, 645, 42, 8, 2),                 // carrier
    P(1, 7, 465, 1175, 1175, 39, 0, 1),               // success
    [D2_WARNING] = P(1, 8, 211, 1510, 950, 48, 0, 1), // warning
};
typedef struct {
  unsigned phase, rate, left;
  int low, out;
  const Patch *patch;
} Lane;
static Lane lane[4];
static unsigned lane_id;
#ifdef __riscv
static unsigned seed;
#else
static unsigned seed = 137;
#endif
static int effects;
static void trigger(unsigned id) {
  if (!id || id >= sizeof patches / sizeof *patches)
    return;
  const Patch *p = patches + id;
  Lane *v = lane + p->lane;
  if (v->left && v->patch->priority > p->priority)
    return;
  v->phase = 0;
  v->rate = p->pitch * 357914u;
  v->patch = p;
  v->left = p->ticks;
  v->low = 0;
}
static inline int effect_frame(const D2Bank *b) {
  Lane *v = lane + (lane_id++ & 3);
  if (v->left) {
    const Patch *p = v->patch;
    int noise = (int)((seed = seed * 1664525u + 1013904223u) >> 24) - 128;
    v->low += (noise - v->low) >> p->filter;
    unsigned rate = v->rate;
#ifdef SOUNDV_STANDARD
    if (p->lane == 3) {
      unsigned age = p->ticks - v->left;
      if (age < 768)
        rate += (768 - age) << 16;
      if (age < 192)
        v->low += (noise - v->low) >> 1;
    }
#endif
    int tone = b->sine[(v->phase += rate) >> 24];
    v->rate += p->delta;
    int dry = tone * p->tone + v->low * p->noise;
    effects -= v->out;
    int env = (int)((--v->left * p->scale) >> 10);
    v->out = (dry * env) >> 14;
    effects += v->out;
  }
  return effects - (effects >> 3);
}

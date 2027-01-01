#pragma once
#include <stdint.h>

// Signed Q16 products round down independently in the two lanes.
// The bank builder checks the headroom needed by the wrapping PADD.H.
static inline int left(uint32_t v) { return (int16_t)v; }
static inline int right(uint32_t v) { return (int32_t)v >> 16; }

#if defined(__riscv) && !defined(D2_SCALAR)
// Goma LM v0.2.1: P draft 0.61 subset, Zilx draft 0.9 and Zicond.
// Use .insn for assemblers without draft mnemonics.
typedef uint32_t Mix;
static inline uint32_t mul_hi(uint32_t a, uint32_t b) {
  uint32_t v;
  __asm__(".insn r 0x3b,7,0x40,%0,%1,%2" : "=r"(v) : "r"(a), "r"(b));
  return v;
}
static inline uint32_t add_pair(uint32_t a, uint32_t b) {
  uint32_t v;
  __asm__(".insn r 0x3b,0,0x40,%0,%1,%2" : "=r"(v) : "r"(a), "r"(b));
  return v;
}
static inline Mix accumulate(Mix sum, uint32_t x, uint32_t gain) {
  return add_pair(sum, mul_hi(x, gain));
}
static inline uint32_t decay(uint32_t gain, unsigned shift) {
  // floor(-gain / 2^shift) implements subtraction of a rounded-up decrement.
  return add_pair(gain, mul_hi(gain, (65536u - (65536u >> shift)) * 65537u));
}
static inline uint32_t reduce(uint32_t a, unsigned shift) {
  uint32_t v;
  if (shift == 1)
    __asm__(".insn i 0x1b,4,%0,%1,-2031" : "=r"(v) : "r"(a));
  else
    __asm__(".insn i 0x1b,4,%0,%1,-2030" : "=r"(v) : "r"(a));
  return v;
}
static inline int limit16(int x) {
  int y;
  __asm__(".insn i 0x1b,4,%0,%1,-465" : "=r"(y) : "r"(x));
  return y;
}
static inline uint32_t output(int l, int r) {
  uint32_t v;
  __asm__(".insn r 0x33,4,4,%0,%1,%2"
          : "=r"(v)
          : "r"(limit16(l)), "r"(limit16(r)));
  return v;
}
#else
// Scalar reference keeps wide, independent sums until the final clamp.
typedef struct {
  int l, r;
} Mix;
static inline Mix accumulate(Mix sum, uint32_t x, uint32_t gain) {
  sum.l += (left(x) * left(gain)) >> 16;
  sum.r += (right(x) * right(gain)) >> 16;
  return sum;
}
static inline uint32_t decay(uint32_t gain, unsigned shift) {
  unsigned a = (uint16_t)gain;
  return (a - ((a + (1u << shift) - 1) >> shift)) * 65537u;
}
static inline uint32_t reduce(uint32_t gain, unsigned shift) {
  return ((uint16_t)gain >> shift) * 65537u;
}
static inline int limit16(int x) {
  return x > 32767 ? 32767 : x < -32768 ? -32768 : x;
}
static inline uint32_t output(int l, int r) {
  return (uint16_t)limit16(l) | ((uint32_t)limit16(r) << 16);
}
#endif

#ifdef __riscv
// Describe the immutable table as an input. Naming only base[index]
// also makes GCC compute a redundant address before the indexed load.
static inline int sine_at(const int8_t *base, unsigned index) {
  int v;
  __asm__(".insn r 0x2f,0,0x68,%0,%1,%2"
          : "=r"(v)
          : "r"(index), "r"(base), "m"(*(const int8_t(*)[256])base));
  return v;
}
static inline uint32_t wave_at(const uint32_t *base, unsigned index) {
  uint32_t v;
  __asm__(".insn r 0x2f,2,0x68,%0,%1,%2"
          : "=r"(v)
          : "r"(index), "r"(base), "m"(*(const uint32_t(*)[768])base));
  return v;
}
static inline unsigned wrap(unsigned next, unsigned size) {
  unsigned v;
  __asm__(".insn r 0x33,5,7,%0,%1,%2" : "=r"(v) : "r"(next), "r"(next - size));
  return v;
}
#else
static inline int sine_at(const int8_t *base, unsigned i) { return base[i]; }
static inline uint32_t wave_at(const uint32_t *base, unsigned i) {
  return base[i];
}
static inline unsigned wrap(unsigned next, unsigned size) {
  return next == size ? 0 : next;
}
#endif

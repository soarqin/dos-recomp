// Use pcrecomp's narrow flag operations in both the game and the probe.
#include "cpu.h"

uint32_t heroes_adc8(uint32_t a, uint32_t b, uint32_t carry) {
    CPU c = {.flags = carry};
    flags_adc(&c, a, b, 8);
    return cpu_flags16(&c);
}

uint32_t heroes_adc16(uint32_t a, uint32_t b, uint32_t carry) {
    CPU c = {.flags = carry};
    flags_adc(&c, a, b, 16);
    return cpu_flags16(&c);
}

uint32_t heroes_sbb16(uint32_t a, uint32_t b, uint32_t carry) {
    CPU c = {.flags = carry};
    flags_sbb(&c, a, b, 16);
    return cpu_flags16(&c);
}

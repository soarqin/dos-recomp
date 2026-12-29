#include "cpu.h"

uint32_t kknd_adc8(uint32_t a, uint32_t b, uint32_t carry) {
    CPU c = {.flags = carry};
    flags_adc(&c, a, b, 8);
    return cpu_flags16(&c);
}

uint32_t kknd_adc16(uint32_t a, uint32_t b, uint32_t carry) {
    CPU c = {.flags = carry};
    flags_adc(&c, a, b, 16);
    return cpu_flags16(&c);
}

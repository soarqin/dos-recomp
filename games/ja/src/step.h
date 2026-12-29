#pragma once
#include "../../../common/step.h"

uint32_t draw_sprite(uint32_t pc);

static inline uint32_t dispatch_block(uint32_t pc) {
    return pc >= 0x5043a8 && pc < 0x5463a8 ? draw_sprite(pc) : step(pc);
}

#ifdef RECOMP_GENERATED_CODE
uint8_t ja_in8(uint32_t port);
#define recomp_in8 ja_in8
#endif

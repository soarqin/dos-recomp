#pragma once
#include <stdint.h>

// Preserve the high-byte-first samples used to record older DOS32 replays.
// Interactive play uses the runtime's normal timer and latch semantics.
static inline uint8_t replay_pit_counter(double seconds, uint32_t divisor, int second) {
    uint32_t count = divisor - (uint32_t)(seconds * 1193182.0) % divisor;
    return (uint8_t)(second ? count : count >> 8);
}

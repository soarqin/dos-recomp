#pragma once
#include "../../../common/step.h"

#ifdef RECOMP_GENERATED_CODE
// Both Smacker feature probes ask for leaf 1. Expose a fixed 486
// profile without MMX on all hosts, including compilers with no CPUID.
#undef CPUID
#define CPUID(a, b, c, d) do { \
    if ((a) != 1) abort(); \
    (a) = 0x480; (b) = 0x800; (c) = 0x80000000u; (d) = 9; \
} while (0)
#endif

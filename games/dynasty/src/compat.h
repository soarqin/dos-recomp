#pragma once
// Only the Win32 primitives used by the pinned Sound Blaster mixer.
#include <SDL3/SDL.h>
#include <stdlib.h>

typedef Sint32 LONG;
typedef SDL_Mutex *CRITICAL_SECTION;
typedef struct { Uint64 QuadPart; } LARGE_INTEGER;

static inline void InitializeCriticalSection(CRITICAL_SECTION *lock) {
    *lock = SDL_CreateMutex();
    if (!*lock)
        abort();
}

static inline void EnterCriticalSection(CRITICAL_SECTION *lock) { SDL_LockMutex(*lock); }
static inline void LeaveCriticalSection(CRITICAL_SECTION *lock) { SDL_UnlockMutex(*lock); }
static inline void QueryPerformanceCounter(LARGE_INTEGER *value) {
    value->QuadPart = SDL_GetPerformanceCounter();
}
static inline void QueryPerformanceFrequency(LARGE_INTEGER *value) {
    value->QuadPart = SDL_GetPerformanceFrequency();
}

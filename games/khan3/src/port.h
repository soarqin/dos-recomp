#include "koei.h"
#include "dos_ems.h"

static bool save_file(const char *path) {
    // MAIN also writes the campaigns carried forward to the world scenario.
    return !SDL_strcasecmp(path, "SAVEDATA.GK2") || !SDL_strcasecmp(path, "SCENARIO.GK2");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x3bc0, 0x43ce, 0x3b44};
    if (!id)
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) {
#ifdef DOS_COVERAGE
    // This KOEI shell launches END on a zero MAIN exit code.
    if (replay_entry && !module && c->ah == 0x4d && result == 1)
        result = 0;
#endif
    if (c->ax == 0x0c00) {
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    }
    return koei_dos(c);
}

static uint8_t bcd(unsigned n) { return (n / 10) * 16 + n % 10; }

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x16 && c->ah == 0x13)
        return true;
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x1a && c->ah == 2) {
        unsigned seconds = elapsed / 1000000;
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            seconds = now / 1000000000;
        c->ch = bcd(seconds / 3600 % 24);
        c->cl = bcd(seconds / 60 % 60);
        c->dh = bcd(seconds % 60);
        c->dl = 0;
        c->flags &= ~FLAG_CF;
        return true;
    }
    return koei_interrupt(c, n);
}

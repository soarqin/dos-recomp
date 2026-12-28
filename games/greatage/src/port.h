#include "bios_keyboard.h"

static int code_module(CPU *c) {
    static unsigned long long next_tick = 54925;
    if (elapsed >= next_tick) {
        next_tick += 54925;
        mem_write32(c, 0x40, 0x6c, mem_read32(c, 0x40, 0x6c) + 1);
    }
    // SDFA stays resident across the four programs in PLAY.BAT.
    if (c->cs < 0x800)
        return 0;
    // Graph allocates EGAVGA.BGI from the Pascal heap above the stack.
    if ((module == 2 || module == 3) && c->cs >= images[module].ss && c->cs < 0xa000 &&
        mem_read32(c, c->cs, 0) == 0xfc1f0e1e) {
        // Before Graph patches the callback slot it contains a plain RET.
        if (c->ip == 0x10 && mem_read8(c, c->cs, 0x10) == 0xc3)
            c->ip = 0x15;
        return 5;
    }
    return module;
}

static bool allow_path(char *path) {
    return !strpbrk(path, ":/\\");
}

static bool slot_file(const char *path) {
    for (int slot = 1; slot <= 10; ++slot) {
        char name[16];
        for (int part = 1; part <= 2; ++part) {
            SDL_snprintf(name, sizeof name, "SAVE(%d).DT%d", slot, part);
            if (!SDL_strcasecmp(name, path))
                return true;
        }
    }
    return false;
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "CONFIG.DAT") || !SDL_strcasecmp(path, "MEM_WAR.DAT") ||
           slot_file(path);
}

static void start_image(int id) {
    static const uint16_t entry[] = {0, 0, 0xb9c, 0x50, 0};
    cpu.ds = cpu.es = psp = images[id].base - 16;
    cpu.ip = entry[id];
    cpu.ax = 0;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    mem_write16(&cpu, 0x40, 0x4a, 80);
    mem_write8(&cpu, 0x40, 0x84, 24);
    // EGAVGA checks the EGA memory bits in the BIOS data area for mode 10h.
    // A 64 KiB adapter would force four colours in the BGI drawing primitives.
    mem_write8(&cpu, 0x40, 0x87, 0x60);
}

static void execute(CPU *c, const char *path) {
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d %04x\n", elapsed, module, c->ax);
    if (module == 4) {
        quit = 1;
        return;
    }
    for (int i = 5; i < 64; i++) {
        if (handles[i])
            SDL_CloseIO(handles[i]);
        handles[i] = NULL;
    }
    mouse_mask = 0;
    mouse_visible = false;
#ifdef DOS_COVERAGE
    // Start at a post-campaign program with the compiled sound driver installed.
    if (!module && (replay_entry == 3 || replay_entry == 4)) {
        load(replay_entry);
        return;
    }
#endif
    load(module + 1);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 6:
        c->al = c->dl;
        if (c->dl == 0xff) {
            c->ah = 0;
            bios_keyboard(c, 0x16);
            if (c->flags & FLAG_ZF)
                c->al = 0;
        } else
            LOG("console %c\n", c->dl);
        return true;
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) == mem_read16(c, 0x40, 0x1c) ? 0 : 0xff;
        return true;
    case 7:
    case 8:
        c->ah = 0;
        return bios_keyboard(c, 0x16);
    case 0x31:
        terminate(c);
        return true;
    case 0x43: {
        char name[64];
        for (int i = 0; i < sizeof name; ++i)
            name[i] = mem_read8(c, c->ds, c->dx + i);
        // GetFAttr also runs while the save has an open read/write handle.
        if (!c->al && memchr(name, 0, sizeof name) && allow_path(name) && SDL_GetPathInfo(name, NULL)) {
            c->cx = 0x20;
        } else {
            c->flags |= FLAG_CF;
            c->ax = 2;
        }
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static uint8_t attr[16], dac[256][3], crtc[256];

static bool interrupt_hook(CPU *c, unsigned n) {
    // This installation only has two of the ten slot pairs. WAR uses Reset
    // before Rewrite (DT1) and before copying MEM_WAR records (DT2). Supply
    // absent files only at the two confirmed save sites, never when loading.
    if (n == 0x21 && c->ax == 0x3d02 && module == 2 && c->cs == 0x5a77 &&
        c->ip == 0x1839 && mem_read16(c, c->ss, c->bp + 4) == 0x5121) {
        unsigned caller = mem_read16(c, c->ss, c->bp + 2);
        if (caller == 0x5cb || caller == 0x289) {
            char name[16];
            for (int i = 0; i < sizeof name; ++i)
                name[i] = mem_read8(c, c->ds, c->dx + i);
            if (memchr(name, 0, sizeof name) && slot_file(name)) {
                SDL_IOStream *slot = game_file(name, "ab");
                if (slot)
                    SDL_CloseIO(slot);
            }
        }
    }
    if (n == 0x10) {
        if (c->ax == 0x1010) {
            attr[6] = 20;
            for (int i = 8; i < 16; ++i)
                attr[i] = 48 + i;
            uint8_t *color = dac[c->bx & 255];
            color[0] = c->dh;
            color[1] = c->ch;
            color[2] = c->cl;
            return true;
        }
        if (c->ah == 5) {
            crtc[12] = (c->al & 1) << 7;
            return true;
        }
        if (c->ax == 0x1a00) {
            c->ax = 0x1a;
            c->bx = 8;
            return true;
        }
        if (c->ah == 0x12 && c->bl == 0x10) {
            c->bx = 3;
            c->cx = 9;
            return true;
        }
        if (!c->ah) {
            LOG("mode %02x\n", c->al);
            mem_write8(c, 0x40, 0x49, c->al);
        }
    }
    return false;
}

// Dos.Intr builds an interrupt frame and transfers via RETF through the IVT.
static bool bios_service(CPU *c) {
    unsigned n = c->ip;
    if (n != 0x33 && n != 0x21 && n != 0x10)
        return false;
    c->ip = pop16(c);
    c->cs = pop16(c);
    c->flags = pop16(c);
    interrupt(c, n);
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x66 || (n >= 0x34 && n <= 0x3e && module == 3)) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x1a && !c->ah) {
        unsigned ticks = elapsed / 54925;
        c->cx = ticks >> 16;
        c->dx = ticks;
        c->al = 0;
        return true;
    }
    if (n == 0x16 && !c->ah && mem_read16(c, 0x40, 0x1a) == mem_read16(c, 0x40, 0x1c)) {
        // Pascal ReadKey retries XOR AH,AH / INT 16h until a key arrives.
        if ((module == 2 && c->ip == 0x31d) || (module == 3 && c->ip == 0x31c))
            c->ip -= 4;
        else
            fail("Unknown ReadKey at %04x:%04x", c->cs, c->ip);
        return true;
    }
    return bios_keyboard(c, n);
}

#include "bios_keyboard.h"
#include "dos_ems.h"

// The game polls INT 33h and relies on the mouse driver for the pointer.
#define SETUP_WINDOW celtic_window
void celtic_window(SDL_Window *window) {
    (void)window;
    SDL_ShowCursor();
}

static int code_module(const CPU *c) {
    for (int i = 0; i < 3; ++i)
        if (c->cs == images[i].base)
            return i;
    return module;
}

static bool allow_path(char *path) {
    const char *name = !SDL_strncasecmp(path, "C:", 2) ? path + 2 : path;
    if (!*name || strlen(name) > 60 || strpbrk(name, ":/"))
        return false;
    const char *slash = strchr(name, '\\');
    if (slash && ((SDL_strncasecmp(name, "GDT\\", 4) && SDL_strncasecmp(name, "PCX\\", 4)) ||
                  !slash[1] || strchr(slash + 1, '\\')))
        return false;
    memmove(path + 3, name, strlen(name) + 1);
    memcpy(path, "XM/", 3);
    if (slash)
        path[6] = '/';
    SDL_strupr(path);
    return true;
}

static bool save_file(const char *path) {
    if (strncmp(path, "XM/", 3))
        return false;
    const char *name = path + 3;
    if (!strcmp(name, "KEEP.DAT") || !strcmp(name, "CONFIG.INF") ||
        !strcmp(name, "ENDID.INF") || !strcmp(name, "MASTERS.DAT"))
        return true;
    static const char *slots[] = {"KPWORLD", "KPHEROS", "KPTRIBE", "KPLPORD", "KPETCDT", "KPMOVDT"};
    for (int i = 0; i < SDL_arraysize(slots); ++i)
        if (!strncmp(name, slots[i], 7) && SDL_isdigit(name[7]) && !strcmp(name + 8, ".DAT"))
            return true;
    return false;
}

static void start_image(int id) {
    static const uint16_t cs[] = {0x200, 0x390, 0x480, 0xb0f, 0x11ca, 0x29e0, 0x191e, 0xf84};
    static const uint16_t ip[] = {0x100, 0x100, 0, 0x14, 0x1e, 0x1c, 0x12, 0x1a};
    if (!id) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    }
    cpu.cs = cs[id];
    cpu.ip = ip[id];
    cpu.ds = cpu.es = psp = images[id].base - (id < 2 ? 0 : 16);
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    cpu.ax = 0;
    for (int i = 0; i < 3; i++)
        mem_write32(&cpu, psp, 0x0a + 4 * i, mem_read32(&cpu, 0, (0x22 + i) * 4));
}

static void execute(CPU *c, const char *path) {
    fail("Unexpected EXEC %s at %04x:%04x", path, c->cs, c->ip);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d %04x\n", elapsed, module, c->ax);
    for (int i = 0; i < 3; i++)
        mem_write32(c, 0, (0x22 + i) * 4, mem_read32(c, psp, 0x0a + 4 * i));
    for (int i = 5; i < 64; ++i)
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    mouse_mask = 0;
#ifdef DOS_COVERAGE
    // A special replay may start the original ending after installing
    // all drivers and running CHECKSYS. Normal play reaches it via CT.
    if (module == 3 && !c->al && replay_entry == 7) {
        load(7);
        return;
    }
#endif
    if (module < 3 || (module == 3 && !c->al) || module == 4)
        load(module + 1);
    else if (module == 5 && c->al >= 2)
        load(6);
    else if (module == 6 && c->al >= 2)
        load(c->al >= 4 ? 7 : c->al == 3 ? 5 : 6);
    else
        quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x06:
        LOG("console %02x\n", c->dl);
        return true;
    case 0x2a: {
        SDL_DateTime dt;
        SDL_Time now = 788918400000000000LL + elapsed * 1000; // 1995-01-01 for replays.
        if ((!headless && !SDL_GetCurrentTime(&now)) || !SDL_TimeToDateTime(now, &dt, !headless))
            fail("DOS date unavailable");
        c->cx = dt.year;
        c->dh = dt.month;
        c->dl = dt.day;
        c->al = dt.day_of_week;
        return true;
    }
    case 0x31:
        terminate(c);
        return true;
    case 0x44:
        if (c->al == 8)
            c->ax = 1;
        else
            c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x38:
        c->bx = 1; // US English.
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x66 || n == 0x18) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x67 && c->ah == 0x44) {
        ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
        // The last group of four windows may extend past the handle.
        // The DOS caller receives status 8Ah for each unused window.
        if (c->ah && c->ah != 0x8a)
            fail("EMS map error %x page %u handle %u", c->ah, c->bx, c->dx);
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x15 && c->ax == 0x5000) {
        c->flags |= FLAG_CF;
        return true;
    }
    if (n == 0x16 && c->ah == 0x13)
        return true;
    if (n == 0x16 && c->ah == 0x12) {
        c->ax = 0;
        return true;
    }
    if (n == 0x16 && (c->ah == 0x10 || c->ah == 0x11))
        c->ah &= 1;
    return bios_keyboard(c, n);
}

#include "bios_keyboard.h"

// The colour screen uses INT 16h. F1h/10h then installs the raw IRQ1
// handler and F1h/11h restores the previous vector.
static void keyboard_scan(unsigned scan) {
    if (mem_read16(&cpu, 0, 0x26) == 0x1038)
        cpu_interrupt16(&cpu, 9, cpu.ip);
    else
        bios_key(scan);
}
#define bios_key keyboard_scan

static void resolve_name(char *name);
static void dos(CPU *c);
static uint16_t dta_seg, dta_off;

static bool allow_path(char *path) {
    if (!*path || path[0] == '/' || path[0] == '\\')
        return false;
    char *slash = strchr(path, '\\');
    if (slash)
        *slash = '/';
    slash = strchr(path, '/');
    return !strpbrk(path, ":\\") && (!slash || (slash != path && !strchr(slash + 1, '/')));
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "SAVE/YOHGAS.SV", 14) &&
           path[14] >= '1' && path[14] <= '5' && !path[15];
}

static int code_module(CPU *c) {
    if (c->cs == images[0].base)
        return 0;
    if (module == 2 && c->cs != images[2].base)
        return 1; // the parent still supplies all Gun'sHip interrupt handlers
    return module;
}

static void start_image(int id) {
    psp = images[id].base - (id ? 16 : 0);
    cpu.ds = cpu.es = psp;
    cpu.ip = id ? 0 : 0x100;
    cpu.ax = 0;
    if (id != 2)
        heap = images[id].base + ((images[id].size + 15) >> 4) + 1;
    dta_seg = psp;
    dta_off = 0x80;
    memset(memory + psp * 16, 0, 256);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
}

static CPU parent;
static uint16_t parent_dta_seg, parent_dta_off, child_status;

static void execute(CPU *c, const char *path) {
    if (module != 1 || SDL_strcasecmp(path, "GunName.Gzx"))
        fail("Unexpected EXEC %s", path);
    uint16_t off = mem_read16(c, c->es, c->bx + 2);
    uint16_t seg = mem_read16(c, c->es, c->bx + 4);
    unsigned size = mem_read8(c, seg, off);
    if (size > 126)
        fail("Invalid GunName command line");
    parent = *c;
    parent_dta_seg = dta_seg;
    parent_dta_off = dta_off;
    load(2);
    for (unsigned i = 0; i <= size; i++)
        mem_write8(c, psp, 0x80 + i, mem_read8(c, seg, off + i));
    mem_write8(c, psp, 0x81 + size, 13);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d status %02x\n", elapsed, module, c->al);
    if (module == 2) {
        child_status = c->al;
        *c = parent;
        module = 1;
        psp = images[1].base - 16;
        dta_seg = parent_dta_seg;
        dta_off = parent_dta_off;
        return;
    }
    if (!module) {
        quit = 1;
        return;
    }
    // PLAY.BAT ends with SB220.COM /R. Reload at the discarded game's
    // PSP, leaving the original resident copy and saved vectors intact.
    module = 0;
    mouse_mask = 0;
    memcpy(memory + psp * 16, images[0].data, images[0].size);
    memcpy(memory + psp * 16 + 0x80, "\003 /R\r", 5);
    mem_write16(c, psp, 2, 0xa000);
    c->cs = c->ss = c->ds = c->es = psp;
    c->sp = images[0].sp;
    c->ip = 0x100;
    c->flags = 0x202;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x2f:
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    case 0x4d:
        c->ax = child_status;
        return true;
    case 0x5b:
    case 0x4e: {
        // F2h function 0Ah queries the size of a named resource via the DTA.
        char name[64];
        unsigned addr = seg_off(c->ds, c->dx);
        size_t limit = SDL_min(sizeof name, MEM_SIZE - addr);
        if (strnlen((char *)memory + addr, limit) < limit) {
            SDL_strlcpy(name, (char *)memory + addr, sizeof name);
            SDL_IOStream *f = !strstr(name, "..") && allow_path(name) ? game_file(name, "rb") : NULL;
            if (c->ah == 0x5b) {
                // Create new. On error 50h the writer reopens the slot in place.
                if (f) {
                    SDL_CloseIO(f);
                    c->flags |= FLAG_CF;
                    c->ax = 0x50;
                } else {
                    c->ah = 0x3c;
                    dos(c);
                }
                return true;
            }
            LOG("find %s %s\n", name, f ? "" : "failed");
            if (f) {
                SDL_DateTime date = {.year = 1995, .month = 12, .day = 22, .hour = 13, .minute = 15};
                if (!headless && save_file(name)) {
                    SDL_PathInfo info;
                    resolve_name(name);
                    if (SDL_GetPathInfo(name, &info))
                        SDL_TimeToDateTime(info.modify_time, &date, true);
                }
                mem_write16(c, dta_seg, dta_off + 22, date.hour << 11 | date.minute << 5 | date.second / 2);
                mem_write16(c, dta_seg, dta_off + 24,
                            SDL_clamp(date.year - 1980, 0, 127) << 9 | date.month << 5 | date.day);
                mem_write32(c, dta_seg, dta_off + 26, SDL_GetIOSize(f));
                SDL_CloseIO(f);
                c->ax = 0;
                return true;
            }
        }
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    }
    case 0x44:
        if (c->al != 8)
            return false;
        c->ax = 1;
        return true;
    case 0x58: {
        // The sound loader selects last fit temporarily. It only needs
        // non-overlapping buffers and restores the previous policy.
        static uint16_t strategy;
        if (c->al == 0)
            c->ax = strategy;
        else if (c->al == 1)
            strategy = c->bx;
        else
            return false;
        return true;
    }
    case 0x36:
        c->ax = 8;
        c->bx = 0x4000;
        c->cx = 512;
        c->dx = 0x8000;
        return true;
    case 0x2a: {
        SDL_DateTime date = {.year = 1996, .month = 5, .day = 25, .day_of_week = 6};
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->cx = date.year;
        c->dh = date.month;
        c->dl = date.day;
        c->al = date.day_of_week;
        return true;
    }
    case 0x31:
        if (!module) {
            load(1);
            return true;
        }
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x60 || n == 0x61 || n == 0x68 || (n >= 0xf1 && n <= 0xf4) ||
        n == 0xf6 || (n >= 0xfa && n <= 0xfc)) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return bios_keyboard(c, n);
}

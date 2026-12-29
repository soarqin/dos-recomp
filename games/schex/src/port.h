#include "bios_keyboard.h"
#include "dos_xms.h"

enum { START = 4 };
static const char *const programs[IMAGE_COUNT] = {
    "XHD.COM", "CDP.COM", "TSR1.EXE", "TSR.EXE", "START.EXE", "FLI.EXE",
    "XLD.EXE", "OP.EXE", "MAIN.EXE", "SENTOU.EXE", "INTER.EXE", "ED.EXE",
};
static CPU parent;
static uint16_t parent_heap, dta_seg, dta_off;
static uint8_t tail[128], status;

static int code_module(CPU *c) {
    static unsigned long long tick;
    if (elapsed >= tick) {
        mem_write32(c, 0x40, 0x6c, elapsed / 54925);
        tick += 54925;
    }
    for (int i = 0; i < START; ++i)
        if (c->cs == images[i].base)
            return i;
    return module;
}

static bool allow_path(char *path) {
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    if (!SDL_strncasecmp(path, "GAME/", 5))
        memmove(path, path + 5, strlen(path + 5) + 1);
    if (!*path || strchr(path, ':') || strstr(path, ".."))
        return false;
    if (!SDL_strncasecmp(path, "DAT/", 4) || !SDL_strncasecmp(path, "VIS/", 4))
        return path[4] && !strchr(path + 4, '/');
    return !strchr(path, '/');
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SCHWA.CFG") || !SDL_strcasecmp(path, "TEMP.SAV") ||
           (!SDL_strncasecmp(path, "SCHWA", 5) && SDL_isdigit(path[5]) &&
            SDL_isdigit(path[6]) && !SDL_strcasecmp(path + 7, ".SAV"));
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - (id < 2 ? 0 : 16);
    cpu.ip = id < 2 ? 0x100 : id == 2 ? 0x2d : 0;
    dta_seg = psp;
    dta_off = 0x80;
    memset(memory + psp * 16, 0, 256);
    memcpy(memory + psp * 16 + 128, tail, sizeof tail);
    mem_write8(&cpu, psp, 129 + tail[0], 13);
    uint16_t env = id > START ? 0x190 : 0x180;
    mem_write16(&cpu, psp, 0x2c, env);
    static const char vars[] = "PATH=C:\\GAME\0\0\1\0C:\\GAME\\";
    memcpy(memory + env * 16, vars, sizeof vars);
    strcpy((char *)memory + env * 16 + sizeof vars - 1, programs[id]);
    if (!id) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        mem_write16(&cpu, 0x40, 0x4a, 80);
        mem_write8(&cpu, 0x40, 0x84, 24);
    }
}

static void execute(CPU *c, const char *path) {
    const char *name = strrchr(path, '\\');
    name = name ? name + 1 : path;
    for (int id = START + 1; id < IMAGE_COUNT; id++) {
        if (module != START || SDL_strcasecmp(name, programs[id]))
            continue;
        uint16_t off = mem_read16(c, c->es, c->bx + 2);
        uint16_t seg = mem_read16(c, c->es, c->bx + 4);
        for (int i = 0; i < sizeof tail; i++)
            tail[i] = mem_read8(c, seg, off + i);
        if (tail[0] > 126)
            fail("Invalid command tail for %s", path);
        if (heap > images[id].base - 16)
            fail("No room for %s above %04x", name, heap);
        LOG("exec %s %.*s heap %04x\n", name, tail[0], tail + 1, heap);
        parent = *c;
        parent_heap = heap;
        cpu_init(c);
        c->mem = memory;
        load(id);
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    status = c->al;
    LOG("%llu exit %d %04x\n", elapsed, module, c->ax);
    for (int i = 5; i < 64; i++) {
        if (handles[i])
            SDL_CloseIO(handles[i]);
        handles[i] = NULL;
    }
    block_count = 0;
    if (module < START) {
        if (c->ah != 0x31)
            fail("Resident driver %s failed to install", programs[module]);
        cpu_init(c);
        c->mem = memory;
        load(module + 1);
    } else if (module == START)
        quit = 1;
    else {
        *c = parent;
        module = START;
        heap = parent_heap;
        dta_seg = psp = images[START].base - 16;
        dta_off = 0x80;
    }
}

#define DOS_OPEN_TIME open_time
static SDL_DateTime dates[64];

static void open_time(unsigned h, const char *path) {
    SDL_PathInfo info;
    if (headless || !SDL_GetPathInfo(path, &info) ||
        !SDL_TimeToDateTime(info.modify_time, &dates[h], true))
        dates[h] = (SDL_DateTime){.year = 1995, .month = 1, .day = 1};
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x08:
        c->ah = 0;
        return bios_keyboard(c, 0x16);
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) == mem_read16(c, 0x40, 0x1c) ? 0 : 0xff;
        return true;
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x29:
        for (int i = 0; i < 16; i++)
            mem_write8(c, c->es, c->di + i, i && i <= 11 ? ' ' : 0);
        c->al = 0;
        return true;
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime date = {.year = 1995, .month = 1, .day = 1};
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->al = date.day_of_week;
        c->cx = date.year;
        c->dh = date.month;
        c->dl = date.day;
        return true;
    }
    case 0x2f:
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    case 0x31:
        terminate(c);
        return true;
    case 0x34:
        c->es = 0x170;
        c->bx = 0;
        return true;
    case 0x3b: {
        char path[64];
        for (int i = 0; i < sizeof path; ++i)
            path[i] = mem_read8(c, c->ds, c->dx + i);
        if (!memchr(path, 0, sizeof path) ||
            (SDL_strcasecmp(path, "C:\\GAME") && SDL_strcasecmp(path, "\\GAME") &&
             SDL_strcasecmp(path, "C:\\GAME\\"))) {
            LOG("chdir failed %.63s\n", path);
            c->flags |= FLAG_CF;
            c->ax = 3;
        }
        return true;
    }
    case 0x41:
    case 0x43:
    case 0x4e: {
        char name[64] = {0};
        for (int i = 0; i < sizeof name; i++) {
            name[i] = mem_read8(c, c->ds, c->dx + i);
            if (!name[i])
                break;
        }
        char *path = name;
        bool valid = memchr(name, 0, sizeof name) != NULL;
        unsigned drive = valid ? cd_path(&path) : 255;
        bool local = drive == 2 && allow_path(path);
        if (c->ah == 0x41) {
            if (local && !SDL_strcasecmp(path, "TEMP.SAV") && SDL_RemovePath(path))
                return true;
        } else {
            SDL_IOStream *file = local ? game_file(path, "rb") : drive == 3 ? cd_open(path) : NULL;
            LOG("stat %s %s\n", valid ? path : "?", file ? "" : "failed");
            if (file) {
                if (c->ah == 0x4e) {
                    mem_write8(c, dta_seg, dta_off + 21, 0x20);
                    mem_write16(c, dta_seg, dta_off + 22, 0);
                    mem_write16(c, dta_seg, dta_off + 24, 0x1e21);
                    mem_write32(c, dta_seg, dta_off + 26, SDL_GetIOSize(file));
                    const char *leaf = strrchr(path, '/');
                    leaf = leaf ? leaf + 1 : path;
                    for (int i = 0; i < 13; i++)
                        mem_write8(c, dta_seg, dta_off + 30 + i, i < 12 && i < strlen(leaf) ? leaf[i] : 0);
                } else
                    c->cx = 0x20;
                SDL_CloseIO(file);
                return true;
            }
        }
        c->flags |= FLAG_CF;
        c->ax = c->ah == 0x4e ? 18 : 2;
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4d:
        c->ax = status;
        return true;
    case 0x4f:
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    case 0x57: {
        if (c->al || c->bx >= SDL_arraysize(handles) || !handles[c->bx]) {
            c->flags |= FLAG_CF;
            c->ax = 6;
            return true;
        }
        SDL_DateTime t = dates[c->bx];
        c->cx = (t.hour << 11) | (t.minute << 5) | (t.second >> 1);
        c->dx = (SDL_clamp(t.year - 1980, 0, 127) << 9) | (t.month << 5) | t.day;
        return true;
    }
    case 0x58:
        c->ax = 0;
        return true;
    }
    return false;
}

#define DOS_SVGA_BANKS 16
#define DOS_SVGA_START display_start
static unsigned bank61, display_start;
static void video_bios(CPU *c);

// CDP uses absolute binary MSF starts and polls Q-channel track numbers in BCD.
static uint8_t bcd(unsigned value) {
    return (value / 10) * 16 + value % 10;
}

static void q_time(CPU *c, uint16_t s, uint16_t p, unsigned sector) {
    mem_write8(c, s, p, bcd(sector / 4500));
    mem_write8(c, s, p + 1, bcd(sector / 75 % 60));
    mem_write8(c, s, p + 2, bcd(sector % 75));
}

static bool cdp_request(CPU *c) {
    uint16_t s = c->es, p = c->bx;
    unsigned size = mem_read8(c, s, p);
    unsigned type = mem_read8(c, s, p + 2);
    bool ok = false;
    if (c->cx != 3)
        return false;
    if (type == 0x84 && size >= 22 && mem_read8(c, s, p + 13) == 1) {
        unsigned msf = mem_read32(c, s, p + 14);
        unsigned start = (msf >> 16) * 4500 + ((msf >> 8) & 255) * 75 + (msf & 255);
        if (start >= 150 && (msf >> 16) < 100 && ((msf >> 8) & 255) < 60 && (msf & 255) < 75)
            ok = cd_play(start - 150, mem_read32(c, s, p + 18));
    } else if (type == 3 && size >= 20 && mem_read16(c, s, p + 18) >= 11) {
        uint16_t seg = mem_read16(c, s, p + 16), off = mem_read16(c, s, p + 14);
        if (mem_read8(c, seg, off) != 12)
            return false;
        // Mounting scans the last audio file but leaves the head at sector
        // zero on the data track. Derive the subchannel from the position.
        unsigned pos = cd_audio.position / CD_SAMPLES, track = 1;
        while (track < cd_last && cd_tracks[track + 1].start <= pos)
            ++track;
        mem_write8(c, seg, off + 1, track == 1 ? 0x41 : 1);
        mem_write8(c, seg, off + 2, bcd(track));
        mem_write8(c, seg, off + 3, 1);
        q_time(c, seg, off + 4, pos - cd_tracks[track].start);
        mem_write8(c, seg, off + 7, 0);
        q_time(c, seg, off + 8, pos + 150);
        ok = true;
    } else
        return false;
    mem_write16(c, s, p + 3, !ok ? 0x8103 : cd_audio.decoder ? 0x300 : 0x100);
    return true;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x1510 && cdp_request(c))
        return true;
    if (n == 0x10 && c->ax == 0x4f02 && (c->bx & 0x3fff) == 0x100) {
        display_start = 0;
        c->ax = 0x61;
        video_bios(c);
        c->ax = 0x4f;
        LOG("VBE 100\n");
        return true;
    }
    if (n == 0x10 && c->ax == 0x4f05) {
        if (c->dx >= DOS_SVGA_BANKS)
            fail("Unexpected VBE bank %u", c->dx);
        bank61 = c->dx;
        c->ax = 0x4f;
        return true;
    }
    if (n == 0x10 && c->ax == 0x4f07 && !c->bx) {
        // MAIN uses (114,819) for the page drawn at bank 8. SENTOU uses
        // (0,512) for bank 5. Both addresses select a whole back buffer.
        if (!c->cx && !c->dx)
            display_start = 0;
        else if (c->cx == 114 && c->dx == 819)
            display_start = 8 * 65536;
        else if (!c->cx && c->dx == 512)
            display_start = 5 * 65536;
        else
            fail("Unexpected VBE display start %u,%u", c->cx, c->dx);
        c->ax = 0x4f;
        return true;
    }
    if (n == 0x10 && !c->ah)
        LOG("mode %02x\n", c->al);
    if (n == 0x21 && c->ah == 0x47 && (!c->dl || c->dl == 3)) {
        for (int i = 0; i < sizeof "GAME"; i++)
            mem_write8(c, c->ds, c->si + i, "GAME"[i]);
        c->flags &= ~FLAG_CF;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x11) {
        c->ax = 0;
        return true;
    }
    if (n == 0x18)
        return true;
    if (n == 0x1a && !c->ah) {
        unsigned ticks = elapsed / 54925;
        c->cx = ticks >> 16;
        c->dx = ticks;
        c->al = 0;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0x80;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4310) {
        c->es = 0xf000;
        c->bx = 0x4310;
        return true;
    }
    if (n == 0x71 || n == 0x75 || n == 0xc8 || n == 0xd8 || n == 0x0a ||
        (n >= 0x34 && n <= 0x3e)) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return bios_keyboard(c, n);
}

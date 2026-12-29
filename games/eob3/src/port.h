#include "bios_keyboard.h"
#include "dos_ems.h"

// CINE and AESOP chain their keyboard hooks to the BIOS ring buffer.
// CHGEN reads the keyboard port itself.
static void keyboard_scan(unsigned scan) {
    unsigned handler = mem_read16(&cpu, 0, 0x26);
    if (module != 2 || handler == 0xf000)
        bios_key(scan);
    if (handler >= 0x200 && handler < 0xa000)
        cpu_interrupt16(&cpu, 9, cpu.ip);
}
#define bios_key keyboard_scan

// Driver load segments depend on the current movie and heap allocation.
static unsigned driver_cs[IMAGE_COUNT];
static uint16_t dta_seg, dta_off;

static int code_module(const CPU *c) {
    // CHGEN reads the BIOS clock directly while calibrating its input loop.
    if ((module == 2 && c->cs == 0x1d62 && c->ip == 0x61) ||
        (module == 1 && c->cs == 0x142b && c->ip == 0x412) ||
        (!module && c->cs == 0xe9d && c->ip == 0x418)) {
        mem_write32(&cpu, 0x40, 0x6c, elapsed / 54925);
    }
    if (c->cs == images[7].base)
        return 7;
    if (c->cs < 0x2500 || c->cs >= 0xa000)
        return module;
    for (int i = 3; i < IMAGE_COUNT; ++i)
        if (driver_cs[i] == c->cs)
            return i;
    // The AIL headers share a copyright string. Include the first
    // dispatch record to distinguish the music and digital drivers.
    static const int drivers[] = {3, 4, 5, 8};
    for (unsigned j = 0; j < SDL_arraysize(drivers); ++j) {
        int i = drivers[j];
        unsigned off = i == 5 ? 256 : 0;
        unsigned size = (i == 4 || i == 8) ? 49 : 16;
        if (!memcmp(memory + 16 * c->cs + off, images[i].data + off, size)) {
            LOG("driver %d %04x\n", i, c->cs);
            driver_cs[i] = c->cs;
            return i;
        }
    }
    return module;
}

static bool in_chargen;

static void local_path(char *path) {
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    if (!SDL_strncasecmp(path, "C:/", 3))
        memmove(path, path + 3, strlen(path + 3) + 1);
    if (in_chargen) {
        if (!SDL_strcasecmp(path, "../TEXTPAT.FNT"))
            strcpy(path, "TEXTPAT.FNT");
        else if (!strchr(path, '/') && strlen(path) < 55) {
            memmove(path + 8, path, strlen(path) + 1);
            memcpy(path, "CHARGEN/", 8);
        }
    }
}

static bool allow_path(char *path) {
    return *path != '/' && !strchr(path, ':') && !strstr(path, "..");
}

static bool save_file(const char *path) {
    if (!SDL_strcasecmp(path, "CHARGEN/EOB3.SCR") ||
        !SDL_strcasecmp(path, "CHARGEN/CREATE.SAV") ||
        !SDL_strcasecmp(path, "CHARGEN/EOSPREFS.DAT"))
        return true;
    if (SDL_strncasecmp(path, "SAVEGAME/", 9))
        return false;
    path += 9;
    if (!SDL_strcasecmp(path, "SAVEGAME.DIR"))
        return true;
    if (SDL_strncasecmp(path, "ITEMS", 5) &&
        (SDL_strncasecmp(path, "LVL", 3) || !SDL_isdigit(path[3]) || !SDL_isdigit(path[4])))
        return false;
    return !SDL_strcasecmp(path + 5, ".TMP") ||
           (path[5] == '_' && SDL_isdigit(path[6]) && SDL_isdigit(path[7]) &&
            SDL_strcasecmp(path + 5, "_00.BIN") && !SDL_strcasecmp(path + 8, ".BIN"));
}

static void start_image(int id) {
    static const char env[] = "PATH=C:\\\0BLASTER=A220 I7 D1 T4\0\0\1\0C:\\AESOP.EXE";
    memcpy(memory + 0x1800, env, sizeof env);
    psp = cpu.ds = cpu.es = cpu.cs - 16;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, 0x17f, 3, 0x40);
    memcpy(memory + psp * 16 + 0x80, "\x0a eye start\r", 12);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    dta_seg = psp;
    dta_off = 0x80;
}

static void execute(CPU *c, const char *path) {
    unsigned seg = mem_read16(c, c->es, c->bx);
    LOG("exec %s -> %04x %04x:%04x\n", path, seg, c->cs, c->ip);
    const char *leaf = strrchr(path, '\\');
    if (leaf)
        path = leaf + 1;
    if (c->al != 3)
        fail("Unexpected EXEC %02x %s", c->al, path);
    if (!SDL_strcasecmp(path, "MGA.OVL") && module == 2 && seg == images[6].base) {
        memcpy(memory + seg * 16, images[6].data, images[6].size);
        driver_cs[6] = seg;
        return;
    }
    if (seg != images[0].base || c->cs != images[7].base)
        fail("Unexpected load %s at %04x from %04x", path, seg, c->cs);
    if (!SDL_strcasecmp(path, "CINE.EXE"))
        module = 1;
    else if (!SDL_strcasecmp(path, "CHGEN.EXE"))
        module = 2;
    else if (!SDL_strcasecmp(path, "AESOP.EXE"))
        module = 0;
    else
        fail("Unknown child %s", path);
    const Image *im = &images[module];
    memset(memory + seg * 16, 0, (c->cs - seg) * 16);
    if (module == 2) {
        // Leave the running loader at 9FE9h and the VGA aperture intact.
        memcpy(memory + seg * 16, im->data, 0x24700);
        memcpy(memory + 0xb0000, im->data + 0xae000, im->size - 0xae000);
    } else {
        memcpy(memory + seg * 16, im->data, im->size);
    }
    // Return through the original stub, pointing it at the unpacked
    // entry and stack instead of PKLITE when replacing CINE with AESOP.
    mem_write16(c, c->cs, 0xf1, im->ss);
    mem_write16(c, c->cs, 0xf3, im->sp);
    mem_write16(c, c->cs, 0xf7, 0);
    mem_write16(c, c->cs, 0xf9, seg);
    memset(driver_cs, 0, sizeof driver_cs);
    dta_seg = psp;
    dta_off = 0x80;
#ifdef DOS_COVERAGE
    // Exercise the three later movies through the original CINE command
    // parser when no pre-cutscene campaign save is available.
    if (module == 1 && replay_entry >= 2 && replay_entry <= 4) {
        mem_write8(c, psp, 0x82, '0' + replay_entry);
        replay_entry = 0;
    }
#endif
}

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0e:
        c->al = 3;
        return true;
    case 0x29:
        // Default FCBs constructed by the Borland exec loader.
        for (int i = 0; i < 128 && mem_read8(c, c->ds, c->si) == ' '; ++i)
            ++c->si;
        for (int i = 0; i < 11; ++i) {
            uint8_t ch = mem_read8(c, c->ds, c->si);
            mem_write8(c, c->es, c->di + 1 + i, ch > ' ' ? SDL_toupper(ch) : ' ');
            if (ch > ' ')
                ++c->si;
        }
        c->al = 0;
        return true;
    case 0x2a:
        c->cx = 1993;
        c->dx = 0x0601;
        c->al = 2;
        return true;
    case 0x2f:
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x3b:
    case 0x41:
    case 0x43:
    case 0x4e: {
        char name[64];
        const char *source = (char *)memory + seg_off(c->ds, c->dx);
        if (strnlen(source, sizeof name) == sizeof name) {
            c->flags |= FLAG_CF;
            c->ax = 3;
            return true;
        }
        SDL_strlcpy(name, source, sizeof name);
        if (c->ah == 0x3b) {
            if (!SDL_strcasecmp(name, "chargen"))
                in_chargen = true;
            else if (!SDL_strcasecmp(name, "..") || !SDL_strcmp(name, "\\"))
                in_chargen = false;
            else {
                c->flags |= FLAG_CF;
                c->ax = 3;
            }
            return true;
        }
        local_path(name);
        if (c->ah == 0x41) {
            // Discard temporary screens after name input and stale level files.
            if (SDL_strcasecmp(name, "CHARGEN/EOB3.SCR") &&
                (SDL_strncasecmp(name, "SAVEGAME/", 9) || !save_file(name) ||
                 SDL_strcasecmp(name + 14, ".TMP"))) {
                c->flags |= FLAG_CF;
                c->ax = 5;
            } else if (!SDL_RemovePath(name)) {
                c->flags |= FLAG_CF;
                c->ax = 2;
            }
            return true;
        }
        SDL_IOStream *f = allow_path(name) ? game_file(name, "rb") : NULL;
        if (!f) {
            c->flags |= FLAG_CF;
            c->ax = c->ah == 0x4e ? 18 : 2;
        } else {
            if (c->ah == 0x4e) {
                mem_write8(c, dta_seg, dta_off + 21, 0);
                mem_write32(c, dta_seg, dta_off + 26, (uint32_t)SDL_GetIOSize(f));
                const char *leaf = strrchr(name, '/');
                SDL_strlcpy((char *)memory + seg_off(dta_seg, dta_off + 30),
                            leaf ? leaf + 1 : name, 13);
            } else {
                c->cx = 0;
            }
            SDL_CloseIO(f);
        }
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x47:
        if (in_chargen)
            memcpy(memory + seg_off(c->ds, c->si), "CHARGEN", 8);
        else
            mem_write8(c, c->ds, c->si, 0);
        return true;
    case 0x57:
        c->cx = 0;
        c->dx = 0x1aa1;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 3:
        fail("Guest breakpoint at %04x:%04x", c->cs, c->ip);
        return true;
    case 0x11:
        c->ax = 0x21;
        return true;
    case 0x12:
        c->ax = 640;
        return true;
    case 0x16:
        if (c->ah == 2) {
            c->al = mem_read8(c, 0x40, 0x17);
            return true;
        }
        return bios_keyboard(c, n);
    case 0x1a:
        if (c->ah)
            return false;
        c->cx = (elapsed / 54925) >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    case 0x66:
        if (mem_read16(c, 0, 0x19a) == 0xf000)
            return false;
        cpu_interrupt16(c, n, c->ip);
        return true;
    case 0x67:
        return dos_ems(c);
    }
    return false;
}

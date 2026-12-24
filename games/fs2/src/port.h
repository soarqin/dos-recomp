#include "dos_ems.h"

// CTMIDI times its hardware probe against the alternating DRAM refresh bit.
#define DOS_PORT_READ fs2_read
static bool fs2_read(uint16_t port, uint8_t *value) {
    static uint8_t refresh;
    if (port != 0x61)
        return false;
    refresh ^= 0x10;
    *value = refresh;
    return true;
}

static int code_module(CPU *c) {
    // The Borland loader stores the allocated CTMIDI segment in DGROUP.
    return c->cs >= 0x49bb && c->cs == mem_read16(c, 0x39ba, 0x4852) ? 1 : 0;
}

static bool allow_path(char *path) {
    if (path[0] && path[1] == ':')
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEFS.IDX") ||
           (strlen(path) == 10 && !SDL_strncasecmp(path, "SAVE", 4) &&
            SDL_isdigit(path[4]) && SDL_isdigit(path[5]) &&
            (path[4] - '0') * 10 + path[5] - '0' < 15 && !SDL_strcasecmp(path + 6, ".DAT"));
}

// The XCSTR files hold 15 rows per glyph. Read them once, like the XMS path.
static uint8_t big5[404992], ank[3840], extension[10950];

static void read_font(const char *name, uint8_t *buf, size_t len) {
    SDL_IOStream *f = game_file(name, "rb");
    if (!f || SDL_ReadIO(f, buf, len) != len)
        fail("Check %s", name);
    SDL_CloseIO(f);
}

static void start_image(int id) {
    read_font("MAPCHIP3.GEM", big5, sizeof big5);
    read_font("MAPCHIP4.GEM", ank, sizeof ank);
    read_font("MAPCHIP5.GEM", extension, sizeof extension);
    psp = cpu.ds = cpu.es = images[id].base - 16;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    static const char env[] = "BLASTER=A220 I5 D1 T4\0\0\1\0FSMAIN.EXE";
    memcpy(memory + 0x1800, env, sizeof env);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4); // VGA CRTC address for page flips
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    static uint16_t dta_seg, dta_off;
    switch (c->ah) {
    case 0x2f:
        c->es = dta_seg ? dta_seg : psp;
        c->bx = dta_seg ? dta_off : 0x80;
        return true;
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x4e: {
        // The driver loader checks the exact filename with findfirst.
        const char *path = (const char *)memory + seg_off(c->ds, c->dx);
        if (seg_off(c->ds, c->dx) > MEM_SIZE - 11 || SDL_strncasecmp(path, "CTMIDI.DRV", 11)) {
            c->ax = 18;
            c->flags |= FLAG_CF;
        } else {
            mem_write32(c, dta_seg, dta_off + 26, images[1].size);
            for (int i = 0; i <= 10; ++i)
                mem_write8(c, dta_seg, dta_off + 30 + i, path[i]);
            c->ax = 0;
        }
        return true;
    }
    case 2:
        LOG("%c", c->dl);
        return true;
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime dt = {.year = 1996, .month = 1, .day = 1, .day_of_week = 1};
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &dt, true);
        c->cx = dt.year;
        c->dh = dt.month;
        c->dl = dt.day;
        c->al = dt.day_of_week;
        return true;
    }
    case 0x33:
        c->dl = 0;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x10 || c->ax != 0x1800)
        return false;
    unsigned size = c->ch ? 30 : 15, index = c->cl;
    const uint8_t *font = ank;
    size_t len = sizeof ank;
    if (c->ch) {
        font = big5;
        len = sizeof big5;
        unsigned row = c->ch;
        if (row < 0xa4)
            index = (uint8_t)(row - 0xa1) * 157;
        else if (c->cx <= 0xc67e)
            index = (row - 0xa4) * 157 + 408;
        else if (row < 0xc9) {
            font = extension;
            len = sizeof extension;
            index = (row - 0xc6) * 157 - 63;
        } else
            index = (row - 0xc9) * 157 + 5809;
        index += (uint8_t)(c->cl - (c->cl > 0x7e ? 0x62 : 0x40));
        if (row >= 0xfa)
            index = 86;
    }
    unsigned offset = size * index;
    // DOS reads at EOF leave the destination unchanged. The main prologue
    // requests an out-of-range code while transitioning between text windows.
    for (unsigned i = 0; i < size && offset + i < len; i++)
        mem_write8(c, c->es, c->si + i, font[offset + i]);
    mem_write8(c, c->es, c->si + size, 0);
    if (c->ch) {
        mem_write8(c, c->es, c->si + size + 1, 0);
        c->eax = 0;
    } else
        c->ax = 0;
    return true;
}

// PLAY.BAT runs MIMIC without a disk pack. The installed files share one directory.
// FSMAIN reads files via DOS but asks INT D3h for sizes and writes saves through it.
static bool mimic(CPU *c) {
    c->flags &= ~FLAG_CF;
    if (c->ah == 4) {
        c->al = 0;
        return true;
    }
    if (c->ax != 0x500 && c->ax != 0x501 && c->ax != 0x300)
        return false;
    char name[64];
    for (unsigned i = 0; i < sizeof name; i++) {
        name[i] = mem_read8(c, c->ds, c->dx + i);
        if (!name[i])
            break;
    }
    if (!memchr(name, 0, sizeof name))
        fail("Invalid MIMIC filename");
    bool write = c->ah == 3;
    if (!allow_path(name) || strstr(name, "..") || !*name || (write && !save_file(name)))
        fail("Unexpected MIMIC path %s", name);
    unsigned addr = seg_off(c->es, c->bx);
    if (write && (addr + c->cx > MEM_SIZE ||
                  c->cx != (!SDL_strcasecmp(name, "SAVEFS.IDX") ? 210 : 16234)))
        fail("Invalid save buffer for %s", name);
    SDL_IOStream *f = game_file(name, write ? "wb" : "rb");
    Sint64 size = -1;
    if (f) {
        if (!write)
            size = SDL_GetIOSize(f);
        else if (SDL_WriteIO(f, memory + addr, c->cx) == c->cx)
            size = c->cx;
        if (!SDL_CloseIO(f))
            size = -1;
    }
    LOG("MIMIC %04x %s %lld\n", c->ax, name, (long long)size);
    if (write && size < 0)
        fail("Cannot save %s", name);
    if (size < 0) {
        c->flags |= FLAG_CF;
        c->ax = 2;
    } else {
        c->ax = size;
        c->dx = size >> 16;
    }
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 0x16:
        c->ax = 0;
        return true;
    case 0x2f:
        if (c->ax == 0x1500) {
            c->bx = 0;
            return true;
        }
        return false;
    case 0x67:
        if (c->ax == 0x4e03) {
            c->ax = 16;
            return true;
        }
        return dos_ems(c);
    case 0xd3:
        return mimic(c);
    }
    return false;
}

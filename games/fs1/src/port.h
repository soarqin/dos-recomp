#include "bios_keyboard.h"
#include "dos_ems.h"

static bool mpu_present;

static void local_path(char *path) {
    if (SDL_isalpha((unsigned char)path[0]) && path[1] == ':')
        memmove(path, path + 2, strlen(path + 2) + 1);
}

static bool allow_path(const char *path) {
    return !strpbrk(path, ":/\\") && !strstr(path, "..");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEFS.IDX") ||
           (!SDL_strncasecmp(path, "SAVE", 4) && (path[4] == '0' || path[4] == '1') &&
            path[5] >= '0' && path[5] <= (path[4] == '0' ? '9' : '4') &&
            !SDL_strcasecmp(path + 6, ".DAT"));
}

static int code_module(CPU *c) { return c->cs == images[0].base ? 0 : module; }

static void start_image(int id) {
    mpu_present = true;
    psp = images[id].base - (id ? 16 : 0);
    cpu.ds = cpu.es = psp;
    cpu.ax = 0;
    cpu.ip = id ? 0 : 0x100;
    memset(memory + psp * 16, 0, 256);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }
static void terminate(CPU *c) {
    LOG("%llu exit %d status %02x\n", elapsed, module, c->al);
    quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x02: // Text-mode output before entering VGA.
        c->al = c->dl;
        return true;
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x1a: // MIMIC file operations do not use the DOS DTA.
        return true;
    case 0x33:
        if (!c->al)
            c->dl = 0;
        return true;
    case 0x31:
        if (!module) {
            load(1);
            return true;
        }
    }
    return false;
}

// PUSHF/CALL FAR through a vector in FSMAIN's runtime.
static bool bios_service(CPU *c) {
    if (c->ip != 0x21)
        return false;
    c->ip = pop16(c);
    c->cs = pop16(c);
    c->flags = pop16(c);
    interrupt(c, 0x21);
    return true;
}

static unsigned bcd(unsigned value) { return value / 10 * 16 + value % 10; }

static bool clock_read(CPU *c) {
    SDL_DateTime date = {.year = 1995, .month = 1, .day = 1, .hour = 12, .minute = 30};
    SDL_Time now;
    if (!headless && SDL_GetCurrentTime(&now))
        SDL_TimeToDateTime(now, &date, true);
    if (c->ah == 4) {
        c->ch = bcd(date.year / 100);
        c->cl = bcd(date.year % 100);
        c->dh = bcd(date.month);
        c->dl = bcd(date.day);
    } else if (c->ah == 2) {
        c->ch = bcd(date.hour);
        c->cl = bcd(date.minute);
        c->dh = bcd(date.second);
        c->dl = 0;
    } else
        return false;
    c->flags &= ~FLAG_CF;
    return true;
}

// XCSTR's DOS/V character service. The font files contain 15 rows per glyph.
static struct {
    uint8_t *data;
    size_t size;
} fonts[3];

#define DOS_PORT_CLOSE close_fonts
static void close_fonts(void) {
    for (unsigned i = 0; i < SDL_arraysize(fonts); ++i)
        SDL_free(fonts[i].data);
}

static void glyph(CPU *c) {
    unsigned lead = c->ch, trail = c->cl;
    unsigned index = trail, bytes = 15;
    static const char *names[] = {"MAPCHIP3.GEM", "MAPCHIP4.GEM", "MAPCHIP5.GEM"};
    unsigned font = 1;
    if (lead) {
        bytes = 30;
        font = 0;
        // XCSTR subtracts in CL before clearing CH. STAGE01.MSG contains
        // a lone A1h before a terminator, which wraps to column C0h.
        uint8_t col = trail - (trail > 0x7e ? 0x62 : 0x40);
        if (lead < 0xa4)
            index = (uint8_t)(lead - 0xa1) * 157 + col;
        else if (c->cx <= 0xc67e)
            index = (lead - 0xa4) * 157 + 0x198 + col;
        else if (lead < 0xc9) {
            font = 2;
            index = (lead - 0xc6) * 157 + col - 63;
        } else
            index = lead < 0xfa ? (lead - 0xc9) * 157 + 0x16b1 + col : 0x56;
    }
    if (!fonts[font].data) {
        SDL_IOStream *file = game_file(names[font], "rb");
        if (!file || !(fonts[font].data = SDL_LoadFile_IO(file, &fonts[font].size, true)))
            fail("Cannot read %s", names[font]);
    }
    // ENDING.MSG includes 99FCh. Like a short DOS read past EOF, leave
    // the unread rows in the caller's buffer and clear the final row.
    size_t offset = index * bytes;
    for (unsigned i = 0; i < bytes && offset + i < fonts[font].size; i++)
        mem_write8(c, c->es, c->si + i, fonts[font].data[offset + i]);
    mem_write8(c, c->es, c->si + bytes, 0);
    if (lead)
        mem_write8(c, c->es, c->si + bytes + 1, 0);
    c->ax = 0;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x10 && c->ax == 0x1800) {
        glyph(c);
        return true;
    }
    return false;
}

// MIMIC's unarchived file services.
static bool mimic(CPU *c) {
    c->flags &= ~FLAG_CF;
    // With a single local directory the cache toggle and drive search need no media change.
    if (c->ah == 4 || c->ah == 8) {
        if (c->ah == 8)
            c->ax = 0;
        return true;
    }
    if (c->ah != 2 && c->ah != 3 && c->ah != 5)
        return false;
    char path[64];
    unsigned i;
    for (i = 0; i < sizeof path; i++) {
        path[i] = mem_read8(c, c->ds, c->dx + i);
        if (!path[i])
            break;
    }
    unsigned pos = seg_off(c->es, c->bx);
    SDL_IOStream *file = NULL;
    if (i < sizeof path) {
        local_path(path);
        if (*path && allow_path(path) && (c->ah != 3 || (save_file(path) && pos + c->cx <= MEM_SIZE)))
            file = game_file(path, c->ah == 3 ? "wb" : "rb");
    }
    LOG("%llu D3 %04x %.63s %04x:%04x %u %s\n", elapsed, c->ax, path, c->es, c->bx, c->cx, file ? "" : "failed");
    Sint64 size = file ? SDL_GetIOSize(file) : -1;
    if (file && c->ah == 2) {
        if (size < 0 || size > MEM_SIZE - pos || SDL_ReadIO(file, memory + pos, size) != size)
            size = -1;
    } else if (file && c->ah == 3) {
        size = SDL_WriteIO(file, memory + pos, c->cx) == c->cx ? c->cx : -1;
    }
    if (file && !SDL_CloseIO(file))
        size = -1;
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
        if (c->ah == 0x12) {
            c->ax = 0;
            return true;
        }
        return bios_keyboard(c, n);
    case 0x1a:
        return clock_read(c);
    case 0x67:
        return dos_ems(c);
    case 0xd2:
        cpu_interrupt16(c, n, c->ip);
        return true;
    case 0xd3:
        return mimic(c);
    }
    return false;
}

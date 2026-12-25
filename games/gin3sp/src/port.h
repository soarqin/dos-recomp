#include "dos_ems.h"
#define DOS_EMS_DEVICE
#define DOS_TICKS_PER_MS 4
#define DOS_VGA_70HZ
#define DOS_IRQ0_EOI
// Match the desktop MIDI device in replays, respecting --no-midi.
#define DOS_REQUIRE_MPU
static const bool mpu_present = false;

static CPU parent;
static unsigned parent_heap, result;
static const char *names[] = {"gin3.com", "open.exe", "gin3ps.exe", "ending.exe"};

static int code_module(const CPU *c) { return module; }
static bool allow_path(char *path) { return !strpbrk(path, ":/\\"); }

static bool save_file(const char *path) {
    static const char *tables[] = {"admiral.dt", "stellar.dt", "planet.dt", "fleet.dt", "ship.dt",
                                   "work.dt"};
    for (unsigned i = 0; i < SDL_arraysize(tables); ++i) {
        size_t n = strlen(tables[i]);
        if (!SDL_strncasecmp(path, tables[i], n) && path[n] >= '0' && path[n] <= '7' && !path[n + 1])
            return true;
    }
    return !SDL_strcasecmp(path, "savedata.idx") || !SDL_strcasecmp(path, "music.ini");
}

static void start_image(int id) {
    extern const uint16_t gin3sp_entry[][2];
    cpu.cs = gin3sp_entry[id][0];
    cpu.ip = gin3sp_entry[id][1];
    cpu.ds = cpu.es = psp = images[id].base - (id ? 16 : 0);
    cpu.ax = 0;
    memset(memory + 16 * psp, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    SDL_strlcpy((char *)memory + 0x1804, names[id], 64);
    if (!id) {
        mem_write16(&cpu, 0x40, 0x63, 0x3d4); // ENDING polls the color CRTC status port.
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
}

static void execute(CPU *c, const char *path) {
    for (int id = 1; !module && id < IMAGE_COUNT; ++id) {
        if (SDL_strcasecmp(path, names[id]))
            continue;
        unsigned at = seg_off(mem_read16(c, c->es, c->bx + 4), mem_read16(c, c->es, c->bx + 2));
        uint8_t tail[128];
        if (at > MEM_SIZE - sizeof tail || memory[at] > 126)
            fail("Invalid EXEC command tail");
        memcpy(tail, memory + at, memory[at] + 2);
        LOG("exec %s %.*s\n", path, tail[0], tail + 1);
        parent = *c;
        parent_heap = heap;
        memset(memory + 0x5f00, 0, 0xa0000 - 0x5f00);
        load(id);
        memcpy(memory + 16 * psp + 0x80, tail, tail[0] + 2);
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    for (int h = 5; h < 64; ++h)
        if (handles[h]) {
            SDL_CloseIO(handles[h]);
            handles[h] = NULL;
        }
    result = c->al;
    *c = parent;
    module = 0;
    heap = parent_heap;
    psp = images[0].base;
    mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x33:
        c->dl = 0;
        return true;
    case 0x43: {
        unsigned at = seg_off(c->ds, c->dx);
        char *name = (char *)memory + at;
        SDL_IOStream *file = NULL;
        if (!c->al && at <= MEM_SIZE - 64 && memchr(name, 0, 64) && allow_path(name) &&
            !strstr(name, ".."))
            file = game_file(name, "rb");
        if (file) {
            SDL_CloseIO(file);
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
    case 0x4d:
        c->ax = result;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x16 && mem_read16(c, 0, 4 * n + 2) != 0xf000) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return false;
}

// The guest DSP probe reads the PIC in-service register to identify IRQ 7.
#define DOS_DSP_IRQ 15
#define DOS_DSP_F2
// The campaign's IRQ1 checks the output buffer status before reading port 60h.
static bool input_port(uint16_t port, uint8_t *value) {
    // ENDING probes 210h first. Only the 220h Sound Blaster has OPL aliases.
    if (port == 0x21a || port == 0x21e) {
        *value = 0;
        return true;
    }
    if (port == 0x20) {
        *value = 1 << (DOS_DSP_IRQ - 8);
        return true;
    }
    if (port != 0x64)
        return false;
    *value = 1;
    return true;
}
#define DOS_PORT_READ input_port

// Datalight INT86 and INT86X fetch the vector and enter it with IRET.
#define DOS_BIOS_SERVICE
static unsigned bcd(unsigned n) { return (n / 10) * 16 + n % 10; }

static bool bios_service(CPU *c) {
    unsigned n = c->ip;
    if (n != 0x10 && n != 0x1a)
        return false;
    c->ip = pop16(c);
    c->cs = pop16(c);
    c->flags = pop16(c);
    if (n == 0x10) {
        interrupt(c, n);
        return true;
    }
    SDL_DateTime date = {.year = 1995, .month = 1, .day = 1, .hour = 12};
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
        fail("Unexpected RTC request %04x", c->ax);
    c->flags &= ~FLAG_CF;
    return true;
}

// Palette services used by the tactical display in addition to the host's
// block DAC transfers. These arrays are defined by common/video.h.
static uint8_t attr[16], dac[256][3];
#define DOS_INTERRUPT_HOOK
static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x10)
        return false;
    if (c->ax == 0x1010) {
        uint8_t *color = dac[c->bx & 255];
        color[0] = c->dh;
        color[1] = c->ch;
        color[2] = c->cl;
        return true;
    }
    if (c->ax == 0x1009) {
        for (int i = 0; i < 16; ++i)
            mem_write8(c, c->es, c->dx + i, attr[i]);
        mem_write8(c, c->es, c->dx + 16, 0);
        return true;
    }
    return false;
}

// ENDING sets the CRTC line compare and start address together to scroll
// through a 480-line page. Display memory restarts at zero after the split.
static uint8_t crtc[256];
static uint16_t display_row(int y, uint16_t at) {
    if (module == 3) {
        unsigned split = crtc[0x18] | ((crtc[7] & 0x10) << 4) | ((crtc[9] & 0x40) << 3);
        if ((unsigned)y + 40 == split + 1)
            return 0;
    }
    return at;
}
#define DOS_PLANAR_ROW display_row

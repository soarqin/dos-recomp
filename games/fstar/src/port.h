#include "bios_keyboard.h"
#include "dos_ems.h"

#define DOS_PORT_READ refresh_bit
#define DOS_REQUIRE_MPU
static bool mpu_present;

// CTMIDI measures delays by polling the AT refresh toggle.
static bool refresh_bit(uint16_t port, uint8_t *value) {
    static uint8_t bit;
    if (port != 0x61)
        return false;
    *value = (bit ^= 0x10);
    return true;
}

static bool allow_path(char *path) {
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    if (!SDL_strncasecmp(path, "C:/", 3))
        memmove(path, path + 3, strlen(path + 3) + 1);
    return *path != '/' && !strchr(path, ':') && !strstr(path, "..");
}

static bool save_file(const char *path) {
    if (!SDL_strcasecmp(path, "FSTAR.INI"))
        return true;
    if (SDL_strncasecmp(path, "GAMESAVE/", 9))
        return false;
    path += 9;
    if (!SDL_strcasecmp(path, "TEMP.DIR"))
        return true;
    return *path >= 'A' && *path <= 'L' &&
           (!path[1] || !SDL_strcasecmp(path + 1, ".DIR") || !SDL_strcasecmp(path + 1, ".LST") ||
            !SDL_strcasecmp(path + 1, ".STA") || !SDL_strcasecmp(path + 1, ".QUE"));
}

static uint16_t drivers[3], dta_seg, dta_off;

static int code_module(CPU *c) {
    for (int i = 0; i < 3; ++i) {
        if (drivers[i] && c->cs == drivers[i])
            return 4 + i;
        if (!c->ip && c->cs >= images[module].ss && c->cs < 0xa000 &&
            !memcmp(memory + c->cs * 16, images[4 + i].data, 32)) {
            drivers[i] = c->cs;
            LOG("driver %d at %04x\n", i, c->cs);
            return 4 + i;
        }
    }
    return module;
}

static void start_image(int id) {
    static const char *names[] = {"GENIUSBZ.EXE", "FSTITLE.EXE", "FSMAIN.EXE", "FSOVER.EXE"};
    static const char *args[] = {" gp", " L u", " L i", ""};
    static const char env[] = "PATH=C:\\\0BLASTER=A220 I5 D1 T4\0";
    mpu_present = true;
    drivers[0] = drivers[1] = drivers[2] = block_count = 0;
    psp = images[id].base - 16;
    dta_seg = cpu.ds = cpu.es = psp;
    dta_off = 128;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    memcpy(memory + 0x1800, env, sizeof env);
    mem_write16(&cpu, 0x180, sizeof env, 1);
    strcpy((char *)memory + 0x1800 + sizeof env + 2, names[id]);
    unsigned n = strlen(args[id]);
    mem_write8(&cpu, psp, 128, n);
    memcpy(memory + psp * 16 + 129, args[id], n);
    mem_write8(&cpu, psp, 129 + n, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d status %02x\n", module, c->al);
    if (module == 3 || c->al) {
        quit = 1;
        return;
    }
    for (int i = 5; i < 64; ++i)
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    mouse_mask = 0;
    memset(memory + 0x1f00, 0, 0xa0000 - 0x1f00);
    cpu_init(c);
    c->mem = memory;
#ifdef DOS_COVERAGE
    // Prepared ending tests supply the same INI that FSMAIN normally writes.
    if (!module && replay_entry == 3) {
        load(3);
        return;
    }
#endif
    load(module + 1);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c) ? 0xff : 0;
        return true;
    case 0x2a:
        c->cx = 1995;
        c->dx = 0x0101;
        c->al = 0;
        return true;
    case 2:
    case 0x33:
    case 0x67:
        return true;
    // The font probe scans an FCB for a volume label. Resources use
    // complete paths from the game root, with no DOS volume label.
    case 0x3b:
        return true;
    case 0x11:
        c->al = 0xff;
        return true;
    case 0x1c:
        c->al = 8;
        c->cx = 512;
        c->dx = 32768;
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 16384;
        c->cx = 512;
        c->dx = 32768;
        return true;
    case 0x47:
        mem_write8(c, c->ds, c->si, 0);
        c->ax = 0x100;
        return true;
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x2f:
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    case 0x4f:
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    case 0x4e:
    case 0x43: {
        unsigned addr = seg_off(c->ds, c->dx);
        unsigned limit = SDL_min(64, MEM_SIZE - addr);
        char name[64];
        if ((c->ah == 0x43 && c->al) || strnlen((char *)memory + addr, limit) == limit) {
            c->flags |= FLAG_CF;
            c->ax = 5;
            return true;
        }
        SDL_strlcpy(name, (char *)memory + addr, sizeof name);
        SDL_IOStream *f = allow_path(name) && !strstr(name, "..") ? game_file(name, "rb") : NULL;
        LOG("stat %s %s\n", name, f ? "" : "missing");
        if (!f) {
            c->flags |= FLAG_CF;
            c->ax = 2;
            return true;
        }
        if (c->ah == 0x4e) {
            const char *file = strrchr(name, '/');
            file = file ? file + 1 : name;
            mem_write8(c, dta_seg, dta_off + 21, 0x20);
            mem_write32(c, dta_seg, dta_off + 22, 0x22210000);
            mem_write32(c, dta_seg, dta_off + 26, SDL_GetIOSize(f));
            for (int i = 0; i < 13; ++i)
                mem_write8(c, dta_seg, dta_off + 30 + i, i < 12 && *file ? *file++ : 0);
        }
        SDL_CloseIO(f);
        c->cx = 0x20;
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80d3 : 0;
        return true;
    case 0x58:
        return true;
    }
    return false;
}

// VBE mode 101h has the same 640x480 indexed layout and 64 KiB window
// as the shared mode 61h implementation. Select banks through its ports.
static void video_bios(CPU *c);

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x10)
        return false;
    if (c->ax != 0x4f05 && c->ax != 0x1012)
        LOG("video %04x bx %04x cx %04x\n", c->ax, c->bx, c->cx);
    if (c->ah != 0x4f)
        return false;
    uint16_t at = c->di;
    if (c->al == 0) {
        mem_write32(c, c->es, at, 0x41534556);
        mem_write16(c, c->es, at + 4, 0x102);
        mem_write16(c, c->es, at + 14, at + 32);
        mem_write16(c, c->es, at + 16, c->es);
        mem_write16(c, c->es, at + 18, 8);
        mem_write16(c, c->es, at + 32, 0x101);
        mem_write16(c, c->es, at + 34, 0xffff);
    } else if (c->al == 1 && c->cx == 0x101) {
        static const uint16_t info[] = {0x1b, 7, 64, 64, 0xa000, 0, 0, 0, 640, 640, 480,
                                        0x1008, 0x0801, 0x0401};
        for (int i = 0; i < SDL_arraysize(info); ++i)
            mem_write16(c, c->es, at + 2 * i, info[i]);
    } else if (c->al == 2 && c->bx == 0x101) {
        c->ax = 0x61;
        video_bios(c);
    } else if (c->al == 5 && !c->bh && c->dx < 8) {
        port_out8(c, 0x3c2, c->dx << 5);
        port_out8(c, 0x3d0, c->dx >> 1);
    } else {
        c->ax = 0x14f;
        return true;
    }
    c->ax = 0x4f;
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x16 && c->ah == 2) {
        c->al = mem_read8(c, 0x40, 0x17);
        return true;
    }
    if (n == 0x11) {
        c->ax = 0;
        return true;
    }
    if (n >= 0x34 && n <= 0x3c) {
        cpu_interrupt16(c, n, c->ip);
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
    if (n == 0x1a && !c->ah) {
        unsigned ticks = elapsed / 54925;
        c->ax = 0;
        c->dx = ticks;
        c->cx = ticks >> 16;
        return true;
    }
    return bios_keyboard(c, n);
}

#define xms standard_xms
#include "dos_xms.h"
#undef xms

void xms(CPU *c) {
    // The main program frees unallocated slots during global destruction.
    if (c->ah == 10 && (!c->dx || c->dx >= SDL_arraysize(blocks_xms) ||
                        !blocks_xms[c->dx].size)) {
        c->ax = 0;
        c->bl = 0xa2;
        return;
    }
    if (c->ah != 15) {
        standard_xms(c);
        return;
    }
    // Windows in the city interface resize their backing store. Move the
    // following handles together, preserving the bytes in the resized block.
    unsigned h = c->dx;
    if (!h || h >= SDL_arraysize(blocks_xms) || !blocks_xms[h].size) {
        c->ax = 0;
        c->bl = 0xa2;
        return;
    }
    unsigned end = blocks_xms[h].start + blocks_xms[h].size, top = end;
    unsigned next = blocks_xms[h].start + 1024u * c->bx;
    for (unsigned i = 1; i < SDL_arraysize(blocks_xms); ++i)
        if (blocks_xms[i].size)
            top = SDL_max(top, blocks_xms[i].start + blocks_xms[i].size);
    if (next + (top - end) > XMS_SIZE) {
        c->ax = 0;
        c->bl = 0xa0;
        return;
    }
    memmove(extended + next, extended + end, top - end);
    for (unsigned i = 1; i < SDL_arraysize(blocks_xms); ++i)
        if (blocks_xms[i].size && blocks_xms[i].start >= end)
            blocks_xms[i].start = next + (blocks_xms[i].start - end);
    blocks_xms[h].size = 1024u * c->bx;
    c->ax = 1;
}

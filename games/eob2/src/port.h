#include "bios_keyboard.h"

// The Big5 input editor restores the BIOS vector while editing a name.
#define BIOS_KEYBOARD
static void keyboard_scan(unsigned scan) {
    if (mem_read16(&cpu, 0, 0x26) == 0x2624)
        cpu_interrupt16(&cpu, 9, cpu.ip);
    else
        bios_key(scan);
}
#define bios_key keyboard_scan

static uint16_t driver;
static void resolve_name(char *name);

static int code_module(CPU *c) {
    // The calibration loop reads the BIOS tick counter directly.
    if (c->cs == 0x2770 && c->ip == 0x59)
        mem_write32(c, 0x40, 0x6c, elapsed / 54925);
    return driver && c->cs == driver ? 1 : 0;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:\\", 3))
        memmove(path, path + 3, strlen(path + 3) + 1);
    return !strpbrk(path, ":/\\");
}

static bool scratch_file(const char *path) {
    return !SDL_strcasecmp(path, "LEVELS.TMP") || !SDL_strcasecmp(path, "EOB2.TMP") ||
           !SDL_strcasecmp(path, "EOBBKG.SCR");
}

static bool save_file(const char *path) {
    return scratch_file(path) || !SDL_strcasecmp(path, "FINAL.SAV") ||
           (strlen(path) == 12 && !SDL_strncasecmp(path, "EOBDATA", 7) &&
            path[7] >= '0' && path[7] <= '5' && !SDL_strcasecmp(path + 8, ".SAV"));
}

static void start_image(int id) {
    cpu.cs = 0x200;
    psp = cpu.ds = cpu.es = cpu.cs - 16;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    static const char env[] = "BLASTER=A220 I5 D1 T4\0\0\1\0C:\\START.EXE";
    memcpy(memory + 0x1800, env, sizeof env);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
}

static void execute(CPU *c, const char *path) {
    const Image *im = &images[1];
    if (c->al != 3 || SDL_strcasecmp(path, "MGA.OVL"))
        fail("Unsupported EXEC %04x %s", c->ax, path);
    driver = mem_read16(c, c->es, c->bx);
    if (driver < 0x3cb8 || driver * 16u + im->size > 0xa0000)
        fail("Unexpected MGA load segment %04x", driver);
    LOG("MGA at %04x\n", driver);
    memcpy(memory + driver * 16, im->data, im->size);
    for (int pos = 0x21; pos <= 0xd9; pos += 4)
        mem_write16(c, driver, pos, driver);
    mem_write16(c, driver, 0x742, driver);
}

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 6:
        LOG("%c", c->dl);
        return true;
    case 0x0e:
        c->al = 3;
        return true;
    case 0x2a:
        c->cx = 1992;
        c->dh = 12;
        c->dl = 15;
        c->al = 2;
        return true;
    case 0x41:
    case 0x43: {
        char name[64];
        unsigned at = seg_off(c->ds, c->dx);
        if (at <= MEM_SIZE - sizeof name) {
            memcpy(name, memory + at, sizeof name);
            name[sizeof name - 1] = 0;
            if (c->ah == 0x43) {
                SDL_IOStream *file = !c->al && allow_path(name) && !strstr(name, "..")
                                         ? game_file(name, "rb")
                                         : NULL;
                if (file) {
                    SDL_CloseIO(file);
                    c->cx = 0x20;
                } else {
                    c->flags |= FLAG_CF;
                    c->ax = 2;
                }
                return true;
            }
            LOG("remove %s\n", name);
            if (scratch_file(name)) {
                resolve_name(name);
                if (SDL_RemovePath(name))
                    return true;
            }
        }
        c->flags |= FLAG_CF;
        c->ax = 5;
        return true;
    }
    case 0x47:
        mem_write8(c, c->ds, c->si, 0);
        c->ax = 0x100;
        return true;
    case 0x44:
        if (c->al == 0x0e)
            c->al = 0;
        else
            c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0;
        return true;
    }
    if (n == 0x15 && c->ah == 0x88) {
        c->ax = 0;
        return true;
    }
    if (n == 0x16)
        return bios_keyboard(c, n);
    if (n == 0x1a && c->ah == 0) {
        c->al = 0;
        c->cx = (elapsed / 54925) >> 16;
        c->dx = elapsed / 54925;
        return true;
    }
    if (n == 0x67) {
        c->ah = 0x80;
        return true;
    }
    return false;
}

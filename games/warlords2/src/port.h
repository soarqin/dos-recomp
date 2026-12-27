#include "bios_keyboard.h"
#include "dos_xms.h"
#include "audio.h"

// The game polls the BIOS shift flags before reading DOS extended keys.
static void keyboard_scan(unsigned scan) {
    unsigned code = scan & 127;
    unsigned bit = code == 54 ? 1 : code == 42 ? 2 : code == 29 ? 4 : code == 56 ? 8 : 0;
    uint8_t *flags = memory + 0x417;
    if (bit) {
        if (scan & 128)
            *flags &= ~bit;
        else
            *flags |= bit;
        return;
    }
    unsigned tail = mem_read16(&cpu, 0x40, 0x1c);
    bios_key(scan);
    if (tail == mem_read16(&cpu, 0x40, 0x1c))
        return;
    uint8_t *ascii = memory + 0x400 + tail;
    if (*flags & 8)
        *ascii = 0;
    else if (*ascii >= 'a' && *ascii <= 'z') {
        if (*flags & 4)
            *ascii &= 31;
        else if (*flags & 3)
            *ascii -= 32;
    }
}
#define bios_key keyboard_scan

static int code_module(const CPU *c) { return module; }

static bool allow_path(char *path) {
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    char *slash;
    while ((slash = strstr(path, "//")))
        memmove(slash, slash + 1, strlen(slash));
    return path[0] != '/' && !strchr(path, ':') && !strstr(path, "..");
}

static bool save_file(const char *path) {
    static const char *names[] = {"CURRENT.HST", "CURRENT.SGN", "WAR2.INI", "DATA/SAVEINFO.DAT",
                                  "DATA/MAPINFO.DAT", "DATA/OPTIONS.DAT", "DATA/OPTIONS.SND", "SAVE/RMAPTEMP.DAT"};
    for (unsigned i = 0; i < SDL_arraysize(names); ++i)
        if (!SDL_strcasecmp(path, names[i]))
            return true;
    return (!SDL_strncasecmp(path, "SAVE/SAVE", 9) || !SDL_strncasecmp(path, "SAVE/RMAP", 9))
           && path[9] >= '0' && path[9] <= '9' && !SDL_strcasecmp(path + 10, ".DAT");
}

static void start_image(int id) {
    cpu.cs = 0x600;
    sample_size = 0;
    music.playing = false;
    music.volume = 100;
    memcpy(memory + 0xf0060, "MIDI", 4);
    psp = cpu.ds = cpu.es = cpu.cs - 16;
    mem_write16(&cpu, psp, 0x2c, 0x500);
    static const char env[] = "PATH=C:\\\0BLASTER=A220 I5 D1 T4\0\0\1\0WARLORD2.EXE";
    memcpy(memory + 0x5000, env, sizeof env);
    if (id)
        strcpy((char *)memory + 0x5000 + sizeof env - sizeof "WARLORD2.EXE", "START.EXE");
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    static uint8_t extended_scan;
    switch (c->ah) {
    case 7:
        if (extended_scan) {
            c->al = extended_scan;
            extended_scan = 0;
        } else {
            c->ah = 0;
            bios_keyboard(c, 0x16);
            if (!c->al)
                extended_scan = c->ah;
        }
        return true;
    case 0x0b:
        c->al = extended_scan || mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c)
                    ? 0xff : 0;
        return true;
    case 0x2a:
        c->cx = 1994;
        c->dx = 0x061c;
        c->al = 2;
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
    if (n == 0x10 && c->ax == 0x1010) {
        port_out8(c, 0x3c8, c->bl);
        port_out8(c, 0x3c9, c->dh);
        port_out8(c, 0x3c9, c->ch);
        port_out8(c, 0x3c9, c->cl);
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n >= 0x34 && n <= 0x3e) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    switch (n) {
    case 0x66:
        return driver(c);
    case 0x12:
        c->ax = 640;
        return true;
    case 0x15:
        if (c->ah != 0x88)
            return false;
        c->ax = 0;
        return true;
    case 0x11:
        c->ax = 0;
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
    case 0x2f:
        if (c->ax == 0x4300) {
            c->al = 0x80;
            return true;
        }
        if (c->ax == 0x4310) {
            c->es = 0xf000;
            c->bx = 0x4310;
            return true;
        }
    }
    return false;
}

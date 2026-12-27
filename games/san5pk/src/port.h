#define DOS_MOUSE_CHAIN 1
#include "bios_keyboard.h"
#include "dos_ems.h"
#include "timbres.h"

// Leave headroom for the nine simultaneous FM voices in battle.
static void mix_fm(int *left, int *right) {
    *left /= 2;
    *right /= 2;
}
#define DOS_PCM_MIX mix_fm

static CPU launcher;
static uint16_t result, parent_heap;

static int code_module(CPU *c) {
    // The installed directory has no CD-DA. Tell the music selector to
    // use BGMSEQ and FMOPL2 after it finishes probing the drive.
    if ((module == 7 && c->cs == 0x2241 && c->ip == 0x49f) ||
        (module == 6 && c->cs == 0xd40 && c->ip == 0x263b) ||
        (module == 8 && c->cs == 0xd40 && c->ip == 0x1f55))
        c->ax = 0;
    if (c->cs == 0xd40 && ((module == 6 && c->ip == 0x265b) ||
                             (module == 8 && c->ip == 0x1f75)))
        c->al = 3; // Same FM driver as MAIN.
    // Skip only the unconditional insert-disc dialog. Keep the drive
    // lookup at 0271 and the subsequent IMODE.S5 read on the selected drive.
    if (module == 7 && c->cs == 0x8dfc && c->ip == 0x255)
        c->ip = 0x271;
    if (c->cs == 0x590 && c->ip == 0x312)
        opl_bank(c);
    // TSR callbacks keep their segments across all three children.
    for (int i = 0; i < 6; i++)
        if (c->cs == images[i].base)
            return i;
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "D:\\", 3))
        memmove(path, path + 3, strlen(path + 3) + 1);
    else if (!SDL_strncasecmp(path, "A:", 2) || !SDL_strncasecmp(path, "C:", 2) ||
             !SDL_strncasecmp(path, "D:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEDATA.S5P") || !SDL_strcasecmp(path, "SAVEDATA.S5") ||
           !SDL_strcasecmp(path, "SWAPFILE.S5") || !SDL_strcasecmp(path, "NBDATA.S5") ||
           !SDL_strcasecmp(path, "NIDATA.S5") || !SDL_strcasecmp(path, "ENDDATA.S5");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x100, 0x100, 0x100, 0, 0x140e, 0x1f7c, 0xd28};
    if (!id) {
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
    cpu.ip = entry[id];
    cpu.ds = cpu.es = psp = images[id].base - (id < 5 ? 0 : 16);
    if (id >= 5)
        memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    cpu.ax = 0;
    // DOS restores these PSP vectors on child exit.
    for (int i = 0; i < 3; i++)
        mem_write32(&cpu, psp, 0x0a + 4 * i, mem_read32(&cpu, 0, (0x22 + i) * 4));
}

static void execute(CPU *c, const char *path) {
    static const char *children[] = {
        "TIMERPC.COM", "TSRMAN.COM", "BGMSEQ.COM", "FMOPL2.COM", "GRP600C.EXE",
        "OPEN.EXE", "MAIN.EXE", "END.EXE",
    };
    for (int i = 0; !module && i < SDL_arraysize(children); i++) {
        if (!SDL_strcasecmp(path, children[i])) {
            launcher = *c;
            parent_heap = heap;
            // Re-executing a TSR for removal must preserve its saved vector.
            int id = i + 1;
            uint16_t base = images[id].base;
            int vector = id == 2 ? 0x2f : 0x33;
            int slot = id == 2 ? 0x132 : 0x8b;
            bool removing = (id == 2 || id == 5) && mem_read16(c, 0, vector * 4 + 2) == base;
            uint32_t saved = mem_read32(c, base, slot);
            load(id);
            if (removing)
                mem_write32(c, base, slot, saved);
            return;
        }
    }
    fail("Unexpected EXEC %s at %04x:%04x", path, c->cs, c->ip);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    for (int i = 0; i < 3; i++)
        mem_write32(c, 0, (0x22 + i) * 4, mem_read32(c, psp, 0x0a + 4 * i));
    for (int i = 5; i < 64; i++) {
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    }
    result = c->al;
    *c = launcher;
    module = 0;
    heap = parent_heap;
    psp = images[0].base;
    mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x5d:
        if (c->al != 6)
            return false;
        c->ds = 0x180; // DOS swappable data area, idle outside DOS calls.
        c->si = 0x80;
        return true;
    case 0x0c:
        if (c->al)
            return false;
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x38:
        c->bx = 886; // Taiwan
        return true;
    case 0x06:
        LOG("console %02x\n", c->dl);
        return true;
    case 0x31:
        terminate(c);
        return true;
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
    if (n == 0x2f && c->ah == 0x15) {
        // CDX.EXE exposes a directory as drive D, with no audio tracks.
        switch (c->al) {
        case 0:
            c->bx = 1;
            c->cx = 3;
            break;
        case 1:
            break;
        case 0x0c:
            c->ax = 0x4957;
            c->bx = 0x0217;
            break;
        case 0x0d:
            mem_write8(c, c->es, c->bx, 3);
            break;
        case 0x10:
            mem_write16(c, c->es, c->bx + 3, c->cx == 3 ? 0x100 : 0x8001);
            break;
        default:
            return false;
        }
        return true;
    }
    // MAIN probes the page just past an allocation and checks AH for 8Ah.
    if (n == 0x67 && c->ah == 0x44) {
        ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
        if (c->ah && c->ah != 0x8a)
            fail("EMS mapping failed with status %02x", c->ah);
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x15 && c->ax == 0x5000) {
        c->flags |= FLAG_CF; // Use the graphics driver's built-in glyphs.
        return true;
    }
    if (n == 0x16) {
        if (c->ah == 0x13)
            return true;
        if (c->ah == 0x12) {
            c->ax = 0;
            return true;
        }
        if (c->ah == 0x10 || c->ah == 0x11)
            c->ah &= 1;
    }
    if (n == 0x11) {
        c->ax = 0;
        return true;
    }
    if (n == 0x2f || n == 0x65 || n == 0x66 || (n >= 0x34 && n <= 0x3c)) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return bios_keyboard(c, n);
}

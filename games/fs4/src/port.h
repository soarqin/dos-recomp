#include "dos_ems.h"

// MIMIC -m64 keeps the launch state and the current game across EXECs.
enum { SHARED = 0xc000 };
static CPU launcher;
static bool child_handle[EMS_HANDLES];
static const char *const programs[] = {"FSMAIN.EXE", "MENU.EXE", "GAME1.EXE", "GAME2.EXE",
                                       "GAME3.EXE"};

static int code_module(CPU *c) { return module; }

static bool allow_path(char *path) {
    if (path[0] && path[1] == ':')
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEFS.IDX") || !SDL_strcasecmp(path, "MCONF.DAT") ||
           (strlen(path) == 10 && !SDL_strncasecmp(path, "SAVE", 4) &&
            SDL_isdigit(path[4]) && SDL_isdigit(path[5]) &&
            (path[4] - '0') * 10 + path[5] - '0' < 15 && !SDL_strcasecmp(path + 6, ".DAT"));
}

static void start_image(int id) {
    if (id) {
        // MIMIC calls each module with a far return frame. Return through
        // the child runtime's own DOS termination stub after the TGL check.
        push16(&cpu, cpu.cs);
        push16(&cpu, 0x46);
    } else {
        cpu.cs = 0x4ce;
        cpu.ip = 0xdc;
    }
    psp = cpu.ds = cpu.es = images[id].base - 16;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    static const char env[] = "BLASTER=A220 I5 D1 T4\0\0\1";
    memcpy(memory + 0x1800, env, sizeof env);
    SDL_strlcpy((char *)memory + 0x1800 + sizeof env, programs[id], 16);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) {
    if (!module) {
        for (int i = 1; i < IMAGE_COUNT; ++i) {
            if (!SDL_strcasecmp(path, programs[i])) {
                launcher = *c;
                load(i);
                return;
            }
        }
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x next %d\n", module, c->ax, mem_read16(c, SHARED, 0));
    if (!module) {
        quit = 1;
        return;
    }
    if (c->al)
        fail("%s exited with DOS status %u. Check the game files and save.", programs[module], c->al);
    // DOS reclaims the child's EMS pages. FSMAIN's shared pages contain
    // the fonts, samples and suspended battle and must survive the handoff.
    for (unsigned i = 1; i < EMS_HANDLES; ++i) {
        if (child_handle[i]) {
            c->ax = 0x4500;
            c->dx = i;
            dos_ems(c);
            child_handle[i] = false;
        }
    }
    mouse_mask = 0;
    module = 0;
    psp = images[0].base - 16;
    *c = launcher;
    c->ax = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 2:
    case 0x0c:
    case 0x1a:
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
    }
    return false;
}

// MIMIC expands SLZ1 resources on INT D3h/0202 and reports the expanded
// length on 0502. The 4 KiB history starts with 0xfee zero bytes.
static void expand(const uint8_t *src, size_t len, uint8_t *out, size_t size) {
    uint8_t window[4096] = {0};
    unsigned pos = 0xfee;
    size_t at = 0;
    while (size) {
        if (at == len)
            fail("Truncated SLZ1 flags");
        unsigned flags = src[at++];
        for (unsigned mask = 1; mask < 256 && size; mask <<= 1) {
            if (at == len)
                fail("Truncated SLZ1 data");
            unsigned a = src[at++], count = 1;
            if (!(flags & mask)) {
                if (at == len)
                    fail("Missing SLZ1 length");
                unsigned b = src[at++];
                a |= (b & 0xf0) << 4;
                count = (b & 15) + 3;
                if (count > size)
                    fail("Invalid SLZ1 length");
            }
            size -= count;
            while (count--) {
                uint8_t value = flags & mask ? a : window[a++ & 4095];
                *out++ = window[pos++ & 4095] = value;
            }
        }
    }
}

static bool mimic(CPU *c) {
    c->flags &= ~FLAG_CF;
    switch (c->ah) {
    case 1: // Install disk prompt callback. All logical drives are present.
    case 4:
        c->al = 0;
        return true;
    case 0xa:
        c->bx = SHARED;
        c->cx = 64;
        return true;
    case 2:
    case 3:
    case 5:
    case 9:
        break;
    default:
        return false;
    }
    char name[64];
    for (unsigned i = 0; i < sizeof name; i++) {
        name[i] = mem_read8(c, c->ds, c->dx + i);
        if (!name[i])
            break;
    }
    if (!memchr(name, 0, sizeof name) || !allow_path(name) || strstr(name, "..") || !*name)
        fail("Invalid MIMIC filename");
    if (c->ah == 9) {
        execute(c, name);
        return true;
    }
    bool write = c->ah == 3;
    unsigned addr = seg_off(c->es, c->bx);
    if (write) {
        unsigned expected = !SDL_strcasecmp(name, "SAVEFS.IDX") ? 210 :
                            !SDL_strcasecmp(name, "MCONF.DAT") ? 12 : 10634;
        if (!save_file(name) || c->cx != expected || addr + expected > MEM_SIZE)
            fail("Invalid write to %s", name);
    }
    SDL_IOStream *f = game_file(name, write ? "wb" : "rb");
    Sint64 size = -1;
    if (f) {
        if (write) {
            if (SDL_WriteIO(f, memory + addr, c->cx) == c->cx)
                size = c->cx;
        } else {
            uint8_t header[8];
            bool packed = SDL_ReadIO(f, header, 8) == 8 && !memcmp(header, "SLZ1", 4);
            size = packed ? cd_word32(header + 4) : SDL_GetIOSize(f);
            if (c->ah == 2 && size > 0) {
                if (size > MEM_SIZE - addr)
                    fail("Invalid buffer for %s", name);
                if (packed) {
                    size_t length;
                    uint8_t *data = SDL_LoadFile_IO(f, &length, false);
                    if (!data)
                        fail("Cannot read %s", name);
                    expand(data, length, memory + addr, size);
                    SDL_free(data);
                } else if (SDL_SeekIO(f, 0, SDL_IO_SEEK_SET) < 0 ||
                           SDL_ReadIO(f, memory + addr, size) != size)
                    fail("Cannot read %s", name);
            }
        }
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
        if (c->ax != 0x1501)
            return false;
        mem_write8(c, c->es, c->bx, 0);
        mem_write32(c, c->es, c->bx + 1, 0xf0000000);
        return true;
    case 0x67: {
        unsigned request = c->ah;
        // The credits font lookup asks for page FFE7 and ignores the EMS
        // error. Return the DOS status and retain the previous mapping.
        if (module == 4 && c->cs == 0x3a06 && c->ax == 0x4400 && c->bx == 0xffe7) {
            ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
            LOG("Credits font page %04x status %02x\n", c->bx, c->ah);
            return true;
        }
        if (!dos_ems(c))
            return false;
        if (module && (request == 0x43 || request == 0x45))
            child_handle[c->dx] = request == 0x43;
        return true;
    }
    case 0xd3:
        return mimic(c);
    }
    return false;
}

#define DOS_INTERRUPT_HOOK
static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x2f || c->ax != 0x1510 || c->cx != 3)
        return false;
    uint16_t seg = c->es, off = c->bx;
    unsigned cmd = mem_read8(c, seg, off + 2);
    if (cmd == 3) {
        uint16_t ds = mem_read16(c, seg, off + 16), p = mem_read16(c, seg, off + 14);
        unsigned op = mem_read8(c, ds, p);
        if (op == 6)
            mem_write32(c, ds, p + 1, 0x210); // Audio capable, door closed, disc loaded
        else if (op != 12)
            return false;
        // The Q-channel poll only checks the busy bit to restart a finished track.
        mem_write16(c, seg, off + 3, cd_audio.decoder ? 0x300 : 0x100);
        return true;
    }
    // FS4 reuses its 20-byte IOCTL header even for the 22-byte play
    // request. The stop before the first IOCTL has a zero length.
    if (cmd != 0x84 && cmd != 0x85)
        return false;
    unsigned size = mem_read8(c, seg, off);
    mem_write8(c, seg, off, cmd == 0x84 ? 22 : 13);
    cd_request(c);
    mem_write8(c, seg, off, size);
    return true;
}

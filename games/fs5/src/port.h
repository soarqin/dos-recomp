// The opening reenables interrupts before its IRQ0 handler sends EOI.
#define DOS_IRQ0_EOI
#define EMS_PAGES 1024
#include "dos_ems.h"
#include "slz.h"
#include "disc.h"

// MIMIC -m64 reserves a shared area outside the child arena.
enum { SHARED = 0xc000 };
static CPU parent;
static uint16_t parent_heap;

static void terminate(CPU *c);

static int code_module(CPU *c) {
    if (module && c->cs == parent.cs && c->ip == parent.ip)
        terminate(c);
    return module;
}

static bool allow_path(char *path) {
    if (path[0] && path[1] == ':')
        memmove(path, path + 2, strlen(path + 2) + 1);
    return *path && !strpbrk(path, ":/\\") && !strstr(path, "..");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "MCONF.DAT") || !SDL_strcasecmp(path, "SAVEFS.IDX") ||
           (strlen(path) == 10 && !SDL_strncasecmp(path, "SAVE", 4) &&
            SDL_isdigit(path[4]) && SDL_isdigit(path[5]) &&
            (path[4] - '0') * 10 + path[5] - '0' < 16 && !SDL_strcasecmp(path + 6, ".DAT"));
}

static void start_image(int id) {
    psp = cpu.ds = cpu.es = images[id].base - 16;
    memset(memory + psp * 16, 0, 256);
    cpu.ip = 4;
    cpu.ax = 0;
    // The MIMIC loader uses a far return and no DOS environment for its children.
    if (id) {
        push16(&cpu, parent.cs);
        push16(&cpu, parent.ip);
    } else
        mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) {
    static const char *names[] = {"menu.exe", "game1.exe", "game2.exe", "game3.exe",
                                  "game4.exe", "game5.exe"};
    for (int i = 0; !module && i < SDL_arraysize(names); ++i) {
        if (!SDL_strcasecmp(path, names[i])) {
            parent = *c;
            parent_heap = heap;
            load(i + 1);
            return;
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
    // MIMIC owns the child's arena. Keep the launcher's shared EMS handle only.
    for (int handle = 2; handle < EMS_HANDLES; ++handle)
        if (ems_s.used[handle]) {
            uint16_t ax = 0x4500, bx = 0, dx = handle;
            ems_int67(memory, &ax, &bx, &dx);
        }
    uint16_t result = c->ax;
    *c = parent;
    c->ax = result;
    module = 0;
    heap = parent_heap;
    psp = images[0].base - 16;
    mouse_mask = block_count = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 2:
        LOG("%c", c->dl);
        return true;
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

static bool mimic(CPU *c) {
    c->flags &= ~FLAG_CF;
    switch (c->ah) {
    case 1:
    case 4:
        c->al = 0;
        return true;
    case 10:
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
    for (unsigned i = 0; i < sizeof name; ++i) {
        name[i] = mem_read8(c, c->ds, c->dx + i);
        if (!name[i])
            break;
    }
    if (!memchr(name, 0, sizeof name) || !allow_path(name))
        fail("Invalid MIMIC path");
    if (c->ah == 9) {
        execute(c, name);
        return true;
    }
    bool write = c->ah == 3;
    unsigned addr = seg_off(c->es, c->bx);
    if (write) {
        unsigned length = !SDL_strcasecmp(name, "MCONF.DAT") ? 12 :
                          !SDL_strcasecmp(name, "SAVEFS.IDX") ? 210 : 10634;
        if (!save_file(name) || addr + c->cx > MEM_SIZE || c->cx != length)
            fail("Invalid write to %s", name);
    }
    SDL_IOStream *f = game_file(name, write ? "wb" : "rb");
    Sint64 size = -1;
    if (f) {
        if (write) {
            if (SDL_WriteIO(f, memory + addr, c->cx) == c->cx)
                size = c->cx;
        } else {
            size = read_asset(f, name, addr, c->ah == 2);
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
    case 0x2f:
        return disc_service(c);
    case 0x67:
        if (c->ax == 0x5301) { // Name a handle. FS5 only refers to it by number.
            c->ah = 0;
            return true;
        }
        if (c->ax == 0x4e03) {
            c->ax = 16;
            return true;
        }
        // FS5 needs a dedicated 64 KiB window for battle tiles. The single
        // EMS frame is remapped for text and audio, so report this optional
        // query as unsupported to select the game's conventional buffer.
        if (c->ax == 0x5801) {
            c->cx = 0;
            c->ah = 0x84;
            return true;
        }
        return dos_ems(c);
    case 0xd3:
        return mimic(c);
    }
    return false;
}

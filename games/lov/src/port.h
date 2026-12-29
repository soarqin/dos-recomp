#include "bios_keyboard.h"

// The Roland driver polls both status bits even when output is muted.
#define DOS_REQUIRE_MPU
static bool mpu_present;

enum { TITLE, RUN, DESIGN, ADLIB = 3, SPEAKER = 7 };
static int next_program, driver;

// The speaker driver programs PIT channel 2 in a single block. AX is
// the divisor on entry. The other three writes clear the speaker gate.
static unsigned divisor, phase;
static void mix_speaker(unsigned sample_rate, int *left, int *right) {
    if (!divisor)
        return;
    uint64_t cycle = (uint64_t)sample_rate * divisor;
    phase = ((uint64_t)phase + 1193182) % cycle;
    int sample = phase < cycle / 2 ? 1600 : -1600;
    *left += sample;
    *right += sample;
}
#define DOS_PCM_MIX(l, r) mix_speaker(rate, l, r)

static int code_module(const CPU *c) {
    // The name editor restores the DOS keyboard vector temporarily.
    if (first != last && (c->flags & FLAG_IF) && mem_read16(&cpu, 0, 9 * 4 + 2) == 0xf000)
        bios_key(keys[first++ & 255]);
    if (module == RUN && c->cs == images[ADLIB].base) {
        if (!driver)
            missing(&cpu);
        if (driver >= SPEAKER) {
            if (c->ip == 0x4f9)
                divisor = c->ax ? c->ax : 65536;
            else if (c->ip == 0x510 || c->ip == 0x2b7 || c->ip == 0x23f)
                divisor = phase = 0;
        }
        return driver;
    }
    return module;
}

static bool game_dos(CPU *c) {
    if (c->ah == 0x2a) {
        SDL_DateTime date = {.year = 1993, .month = 6, .day = 1, .day_of_week = 2};
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->cx = date.year;
        c->dh = date.month;
        c->dl = date.day;
        c->al = date.day_of_week;
        return true;
    }
    if ((c->ah == 6 && c->dl == 0xff) || c->ah == 7) {
        unsigned head = mem_read16(c, 0x40, 0x1a);
        if (head == mem_read16(c, 0x40, 0x1c)) {
            c->flags |= FLAG_ZF;
            if (c->ah == 7) {
                // Re-enter the MOV AH,7 / INT 21h block, or the second
                // INT alone for an extended key.
                c->ip -= (c->ip == 0x1b70 || c->ip == 0xffc) ? 4 : 2;
            }
            c->al = 0;
        } else {
            c->flags &= ~FLAG_ZF;
            c->al = mem_read8(c, 0x40, head);
            mem_write16(c, 0x40, 0x1a, next_key(head));
        }
        return true;
    }
    return c->ah == 2;
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SNDDVR") || !SDL_strcasecmp(path, "AUTOLOAD") ||
           !SDL_strcasecmp(path, "START.DAT") ||
           (!SDL_strncasecmp(path, "LOV1_", 5) && path[5] >= '1' && path[5] <= '8' &&
            !SDL_strcasecmp(path + 6, ".SAV")) ||
           (!SDL_strncasecmp(path, "CHAR", 4) &&
            ((path[4] == '0' && path[5] >= '1' && path[5] <= '9') ||
             (path[4] == '1' && path[5] >= '0' && path[5] <= '6')) &&
            !SDL_strcasecmp(path + 6, ".DAT"));
}

static bool allow_path(const char *path) { return !strpbrk(path, "/\\:"); }

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x33 && c->ax == 0x0b) {
        // RUN switches from the bottom panel to relative turning on right click.
        c->cx = mouse_dx;
        c->dx = mouse_dy;
        mouse_dx = mouse_dy = 0;
        return true;
    }
    if (n == 0x10 && c->ax == 0x1a00) {
        c->ax = 0x1a;
        c->bx = 8; // VGA with a color display
        return true;
    }
    if (n != 0x21 || (c->ah != 0x3c && c->ah != 0x3d))
        return false;
    unsigned addr = seg_off(c->ds, c->dx);
    const char *name = (const char *)memory + addr;
    if (!memchr(name, 0, SDL_min(64, MEM_SIZE - addr)))
        return false;
    if (c->ah == 0x3c) {
        // LOV.BAT consumes these empty files immediately after EXIT.
        if (!SDL_strcasecmp(name, "gtquit"))
            next_program = -1;
        else if (!SDL_strcasecmp(name, "gtdes"))
            next_program = DESIGN;
        else if (!SDL_strcasecmp(name, "gttitle"))
            next_program = TITLE;
        else
            return false;
        c->flags &= ~FLAG_CF;
        c->ax = 5;
        return true;
    }
    static const char *drivers[] = {
        "ADLIB.EFF", "ADLIB.MUS", "ROLAND.EFF", "ROLAND.MUS", "SPEAKER.EFF", "SPEAKER.MUS",
    };
    for (unsigned i = 0; i < SDL_arraysize(drivers); ++i)
        if (!SDL_strcasecmp(name, drivers[i]))
            driver = i + ADLIB;
    return false;
}

static void start_image(int id) {
    // Reserve the packed image, its extra paragraphs and an MCB. RUN
    // allocates its driver last, at 8130h, before the small font buffer.
    static const uint16_t arenas[] = {0x57e, 0x29a7, 0x6f6};
    heap = arenas[id];
    cpu.ax = cpu.bx = cpu.cx = cpu.dx = cpu.bp = cpu.si = cpu.di = 0;
    cpu.ds = cpu.es = psp = images[id].base - 16;
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    next_program = id == RUN ? -1 : RUN;
    mpu_present = id == RUN;
    driver = 0;
    divisor = phase = 0;
}

static void execute(CPU *c, const char *path) { fail("Unexpected LOV EXEC"); }

static void terminate(CPU *c) {
    for (int i = 5; i < 64; ++i)
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    if (next_program < 0) {
        quit = 1;
        return;
    }
    mouse_mask = 0;
    load(next_program);
}

static bool game_interrupt(CPU *c, unsigned n) { return false; }

#define DOS_REQUIRE_MPU
static bool mpu_present;

static void resolve_name(char *name);
static SDL_DateTime slot_dates[64];

static void slot_opened(unsigned handle, const char *path) {
    SDL_DateTime date = {.year = 1996, .month = 1, .day = 1};
    if (!headless) {
        SDL_PathInfo info;
        char name[64];
        SDL_strlcpy(name, path, sizeof name);
        resolve_name(name);
        if (SDL_GetPathInfo(name, &info))
            SDL_TimeToDateTime(info.modify_time, &date, true);
    }
    slot_dates[handle] = date;
}
#define DOS_OPEN_TIME slot_opened

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "EFC\\", 4))
        path[3] = '/';
    if (!SDL_strncasecmp(path, "EFC/", 4))
        path += 4;
    return *path && !strpbrk(path, "/\\:");
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "GAME", 4) && SDL_isdigit(path[4]) &&
           SDL_isdigit(path[5]) && SDL_strncmp(path + 4, "16", 2) <= 0 &&
           !SDL_strcasecmp(path + 6, ".DAT");
}

static int code_module(const CPU *c) {
    return c->cs == images[0].base ? 0 : module;
}

static void start_image(int id) {
    mpu_present = true;
    cpu.ds = cpu.es = psp = images[id].base - (id ? 16 : 0);
    cpu.ip = id ? 0 : 0x100;
    heap = images[id].base + ((images[id].size + 15) >> 4) + 1;
    memset(memory + psp * 16, 0, 256);
    mem_write8(&cpu, psp, 0x81, 13);
    if (id) {
        cpu.ax = 0;
        mem_write16(&cpu, psp, 0x2c, 0x3e0);
        memcpy(memory + 0x3e00, "PATH=.\0\0\1\0C:\\DF.EXE", 20);
    }
}

static void execute(CPU *c, const char *path) {
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d status %02x\n", elapsed, module, c->al);
    if (!module) {
        quit = 1;
        return;
    }
    // PLAY.BAT removes the resident driver using a second COM instance.
    module = 0;
    mouse_mask = 0;
    memcpy(memory + psp * 16, images[0].data, images[0].size);
    memcpy(memory + psp * 16 + 0x80, "\003 /R\r", 5);
    mem_write16(c, psp, 2, 0xa000);
    c->cs = c->ss = c->ds = c->es = psp;
    c->sp = images[0].sp;
    c->ip = 0x100;
    c->flags = 0x202;
}

// Borland sbrk grows the PSP block between allocations by the graphics
// library. Keep the library's last-fit blocks alive across those resizes.
#define DOS_INTERRUPT_HOOK
static uint16_t strategy;
static struct {
    unsigned start, end;
} arena[256];
static unsigned used;

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x21 || !module || c->ah < 0x48 || c->ah > 0x4a)
        return false;
    c->flags &= ~FLAG_CF;
    unsigned largest = 0;
    if (c->ah == 0x48) {
        unsigned pos = 0, seg = 0;
        for (unsigned i = 0; i <= used; ++i) {
            unsigned start = i ? arena[i - 1].end + 1 : heap;
            unsigned end = i == used ? 0xa000 : arena[i].start - 1;
            if (start >= end)
                continue;
            largest = SDL_max(largest, end - start);
            if (end - start >= c->bx) {
                pos = i;
                seg = strategy == 2 ? end - c->bx : start;
                if (strategy != 2)
                    break;
            }
        }
        if (seg && used < SDL_arraysize(arena)) {
            memmove(arena + pos + 1, arena + pos, (used - pos) * sizeof arena[0]);
            used++;
            arena[pos].start = c->ax = seg;
            arena[pos].end = seg + c->bx;
            mem_write16(c, seg - 1, 3, c->bx);
            return true;
        }
    } else if (c->ah == 0x4a && c->es == psp) {
        largest = (used ? arena[0].start - 1 : 0xa000) - psp;
        if (c->bx <= largest) {
            heap = psp + c->bx + 1;
            mem_write16(c, psp - 1, 3, c->bx);
            return true;
        }
    } else {
        unsigned i = 0;
        while (i < used && arena[i].start != c->es)
            ++i;
        if (i == used) {
            c->flags |= FLAG_CF;
            c->ax = 9;
            return true;
        }
        if (c->ah == 0x49) {
            --used;
            memmove(arena + i, arena + i + 1, (used - i) * sizeof arena[0]);
            return true;
        }
        largest = (i + 1 < used ? arena[i + 1].start - 1 : 0xa000) - c->es;
        if (c->bx <= largest) {
            arena[i].end = c->es + c->bx;
            mem_write16(c, c->es - 1, 3, c->bx);
            return true;
        }
    }
    LOG("no memory %04x %04x largest %04x\n", c->ax, c->bx, largest);
    c->flags |= FLAG_CF;
    c->ax = 8;
    c->bx = largest;
    return true;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0c:
        first = last;
        return c->al == 0;
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime date = {.year = 1996, .month = 1, .day = 1, .day_of_week = 1};
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->cx = date.year;
        c->dh = date.month;
        c->dl = date.day;
        c->al = date.day_of_week;
        return true;
    }
    case 0x36:
        c->ax = 8;
        c->bx = 0x4000;
        c->cx = 512;
        c->dx = 0x8000;
        return true;
    case 0x43: {
        if (c->al)
            return false;
        unsigned addr = seg_off(c->ds, c->dx);
        char name[64];
        const char *path = (const char *)memory + addr;
        size_t limit = SDL_min(sizeof name, MEM_SIZE - addr);
        SDL_IOStream *file = NULL;
        if (strnlen(path, limit) < limit) {
            SDL_strlcpy(name, path, sizeof name);
            if (!strstr(name, "..") && allow_path(name))
                file = game_file(name, "rb");
        }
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
        if (c->al)
            return false;
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x57: {
        if (c->al || c->bx >= SDL_arraysize(slot_dates))
            return false;
        SDL_DateTime date = slot_dates[c->bx];
        c->cx = date.hour << 11 | date.minute << 5 | date.second / 2;
        c->dx = SDL_clamp(date.year - 1980, 0, 127) << 9 | date.month << 5 | date.day;
        return true;
    }
    case 0x58:
        // The graphics library saves and restores the allocation policy.
        if (c->al == 0)
            c->ax = strategy;
        else if (c->al == 1)
            strategy = c->bx;
        else
            return false;
        return true;
    }
    if (c->ah == 0x31 && !module) {
        load(1);
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x60 || n == 0x61) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x1a && c->ah == 0) {
        unsigned ticks = elapsed / 54925;
        c->cx = ticks >> 16;
        c->dx = ticks;
        c->al = 0;
        return true;
    }
    return false;
}

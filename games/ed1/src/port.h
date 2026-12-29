// PLAY.BAT installs NONE and CDDRV before STARTUP runs the four children.
static const char *children[] = {"START.EXE", "PROG.EXE", "ENDING.EXE", "END.EXE"};
static CPU parent_cpu;
static uint16_t parent_heap;
static uint8_t child_status;
static unsigned event_record;

static int code_module(CPU *c) {
    if (module >= 2 && c->cs == images[1].base)
        return 1;
    if (module >= 3 && c->cs == images[2].base)
        return 2;
    // Observe the real file request. Some events replace themselves at
    // E000h without updating PROG's cached map number at 1172h.
    if (module == 5 && c->ip == 0x319b && c->ax == c->cs && c->di == 0xe000) {
        event_record = c->dl * 8 + (c->dh & 15);
        LOG("event %u\n", event_record);
    }
    if (module == 5 && c->ip >= 0xdc00) {
        bool battle = c->ip < 0xe000;
        unsigned id = battle ? 896 + mem_read8(c, c->cs, 0x1174) : event_record;
        if (id < 256 || id >= IMAGE_COUNT || (!battle && id >= 896) || !images[id].step)
            fail("Unknown ED1 record %u at %04x:%04x", id, c->cs, c->ip);
        return id;
    }
    return module;
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "DATA.002") || !SDL_strcasecmp(path, "SAVEFLAG.DAT") ||
           !SDL_strcasecmp(path, "ED1.INI");
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "EFFECT\\", 7))
        path[6] = '/';
    return !strpbrk(path, ":\\") && (!strchr(path, '/') ||
        (!SDL_strncasecmp(path, "EFFECT/", 7) && !strchr(path + 7, '/')));
}

static void start_image(int id) {
    if (!id) {
        if (cd_last != 20)
            fail("ED1 requires a 20-track CD. Check %s.", GAME_ARCHIVE);
        // STARTUP retries missing children indefinitely in its DOS open loop.
        for (unsigned i = 0; i < SDL_arraysize(children); ++i) {
            SDL_IOStream *file = game_file(children[i], "rb");
            if (!file)
                fail("Missing ED1 program %s", children[i]);
            SDL_CloseIO(file);
        }
    }
    bool com = id >= 1 && id <= 3;
    cpu.ip = com ? 0x100 : 0;
    cpu.ax = 0;
    cpu.ds = cpu.es = psp = images[id].base - (com ? 0 : 16);
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
}

static void execute(CPU *c, const char *path) {
    if (module == 3)
        for (unsigned i = 0; i < SDL_arraysize(children); ++i)
            if (!SDL_strcasecmp(path, children[i])) {
                parent_cpu = *c;
                parent_heap = heap;
                load(4 + i);
                return;
            }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        load(1);
    } else if (module >= 4) {
        child_status = c->al;
        *c = parent_cpu;
        heap = parent_heap;
        psp = images[3].base;
        module = 3;
    } else {
        quit = 1;
    }
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x31:
        if (module != 1 && module != 2)
            return false;
        load(module + 1);
        return true;
    case 0x43:
        c->cx = 0x20;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4d:
        c->ax = child_status;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x1a && !c->ah) {
        c->cx = elapsed / 54925 >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    }
    if (n < 0x60 || n > 0x62)
        return false;
    cpu_interrupt16(c, n, c->ip);
    return true;
}

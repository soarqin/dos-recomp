#define DOS_IRQ0_EOI
static void resolve_name(char *);

static const char *const members[] = {
#include "ed2_members.h"
};
_Static_assert(SDL_arraysize(members) + 9 == IMAGE_COUNT, "Unexpected ED2 module count");
static int scene, monster;

static int member(CPU *c, const char *directory) {
    unsigned addr = seg_off(c->ds, c->dx);
    const char *path = (const char *)memory + addr;
    size_t prefix = strlen(directory);
    if (addr <= MEM_SIZE - 64 && memchr(path, 0, 64) && !SDL_strncasecmp(path, directory, prefix)) {
        for (int i = 0; i < SDL_arraysize(members); i++)
            if (!SDL_strcasecmp(path + prefix, members[i]))
                return 9 + i;
    }
    fail("Unknown ED2 %s program at %04x:%04x", directory, c->cs, c->ip);
    return 0;
}

static int code_module(CPU *c) {
    if (module == FIRST_IMAGE)
        return FIRST_IMAGE;
    if (c->cs == images[0].base)
        return 0;
    if (c->cs == images[1].base)
        return 1;
    if (c->cs == images[2].base)
        return 2;
    if (c->cs == images[7].base)
        return 7;
    if (module == 2 && c->cs == images[3].base)
        module = 3;
    if (module == 5 && c->ip >= 0xdca4) {
        int id = c->ip >= 0xf4b0 ? monster : scene;
        if (!id)
            missing(c);
        return id;
    }
    return module;
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "ED2-98.CFG") ||
           (strlen(path) == 14 && !SDL_strncasecmp(path, "SAVE/S_", 7) &&
            SDL_isdigit(path[7]) && SDL_isdigit(path[8]) &&
            (SDL_isdigit(path[9]) || !SDL_strcasecmp(path + 7, "00@.DAT")) &&
            !SDL_strcasecmp(path + 10, ".DAT"));
}

static bool allow_path(char *path) {
    char *slash = strchr(path, '\\');
    if (slash)
        *slash = '/';
    if (strchr(path, ':') || strchr(path, '\\'))
        return false;
    slash = strchr(path, '/');
    if (!slash)
        return true;
    if (strchr(slash + 1, '/'))
        return false;
    static const char *dirs[] = {"CHR/", "EFFECT/", "GRP/", "MAP/", "MON/", "SAVE/", "SCENA/"};
    for (int i = 0; i < SDL_arraysize(dirs); i++)
        if (!SDL_strncasecmp(path, dirs[i], strlen(dirs[i])))
            return true;
    return false;
}

static void start_image(int id) {
    if (id == FIRST_IMAGE) {
        if (cd_last != 33)
            fail("ED2 requires a 33-track CD. Check %s.", GAME_ARCHIVE);
        char dir[64] = "SAVE";
        resolve_name(dir);
        if (!SDL_CreateDirectory(dir))
            fail("Cannot open the ED2 save directory: %s", SDL_GetError());
    }
    cpu.ip = id < 2 ? 0x100 : id == 2 ? 0x1060 : 0;
    cpu.ax = 0;
    cpu.ds = cpu.es = psp = images[id].base - (id < 2 ? 0 : 16);
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (module == FIRST_IMAGE) {
        load(0);
        return;
    }
    quit = 1;
}

static bool local_path(unsigned addr, char name[64]) {
    if (addr > MEM_SIZE - 64 || !memchr(memory + addr, 0, 64))
        return false;
    char *path = (char *)memory + addr;
    if (cd_path(&path) != 2 || !*path || strstr(path, ".."))
        return false;
    SDL_strlcpy(name, path, 64);
    return allow_path(name);
}

static bool game_dos(CPU *c) {
    char name[64];
    switch (c->ah) {
    case 0x31:
        if (module < 2) {
            load(module + 1);
            return true;
        }
        return false;
    case 0x41:
        if (local_path(seg_off(c->ds, c->dx), name) && save_file(name) &&
            !SDL_strncasecmp(name, "SAVE/", 5)) {
            resolve_name(name);
            if (SDL_RemovePath(name))
                return true;
        }
        c->flags |= FLAG_CF;
        c->ax = 5;
        return true;
    case 0x43:
        c->cx = 0x20;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4e: {
        SDL_IOStream *file = local_path(seg_off(c->ds, c->dx), name) ? game_file(name, "rb") : NULL;
        if (file) {
            SDL_CloseIO(file);
        } else {
            c->flags |= FLAG_CF;
            c->ax = 18;
        }
        return true;
    }
    case 0x57: {
        // Use a deterministic DOS date for replay.
        c->cx = 0;
        c->dx = 0x2021;
        SDL_PathInfo info;
        SDL_DateTime date;
        if (!headless && local_path(seg_off(images[3].base, module == 3 ? 0x1b87 : 0xa4bc), name) && save_file(name)) {
            resolve_name(name);
            if (SDL_GetPathInfo(name, &info) && SDL_TimeToDateTime(info.modify_time, &date, true)) {
                c->cx = (date.hour << 11) | (date.minute << 5) | (date.second / 2);
                c->dx = (SDL_clamp(date.year - 1980, 0, 127) << 9) | (date.month << 5) | date.day;
            }
        }
        return true;
    }
    case 0xff:
        // The menu's optional driver notification has no return value.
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
    // The disk error service calls INT 44h when a numbered save is absent.
    // UTY and ENDING install handlers. PROG leaves the BIOS IRET vector.
    if (n != 0x44 && (n < 0x60 || n > 0x68))
        return false;
    if (n == 0x65 && module == 5 && c->ah == 0x80 && c->cx == images[5].base) {
        if (c->di == 0xdca4)
            scene = member(c, "SCENA\\");
        else if (c->di == 0xf4b0)
            monster = member(c, "MON\\");
    }
    if (n == 0x65 && c->ah == 0x81) {
        // Service 81h reads the selected image and IRETs to CX:DI.
        char name[64];
        if (!local_path(seg_off(c->ds, c->dx), name))
            fail("Invalid ED2 overlay path");
        if (!SDL_strcasecmp(name, "OPENING.JUN"))
            module = 4;
        else if (!SDL_strcasecmp(name, "PROG.JUN"))
            module = 5;
        else if (!SDL_strcasecmp(name, "ENDING.JUN"))
            module = 6;
        else if (!SDL_strcasecmp(name, "UTY.JUN"))
            module = 3;
        else
            fail("Unknown ED2 overlay %s", name);
        LOG("%llu overlay %d %04x:%04x\n", elapsed, module, c->cx, c->di);
    }
    cpu_interrupt16(c, n, c->ip);
    return true;
}

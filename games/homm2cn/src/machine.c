#include "port.h"
#include "step.h"
#include <stdarg.h>

static uint32_t previous_pc;
int pointer_x = 320, pointer_y = 240;
int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("HEROES2.EXE missing %08x from %08x esp=%08x", pc, previous_pc, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // The guest chains with PUSHFD / CALL FAR. The BIOS timer also
        // delivers INT 1Ch before returning through that interrupt frame.
        if (dos32_default_vector(pc) >= 0) {
            uint32_t resume = MEM32(g_esp);
            if (dos32_default_vector(pc) == 8)
                recomp_int(0x1c);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        if (((pc >= 0x496f00 && pc < 0x4a0700) || pc == 0x4a8c80) &&
            miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        // Miles millisecond clock and DPMI lock/unlock. The guest RAM
        // already has a stable address for the lifetime of the host.
        if (pc == 0x4ac89e || pc == 0x4ac600 || pc == 0x4ac6a0) {
            g_eax = pc == 0x4ac89e ? (uint32_t)(dos32_time() * 1000.0) : 1;
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        // The game adds raw INT 33h function 0Bh deltas to its own cursor.
        // DOS initialized the mouse in text mode, before switching to 640x480.
        if (pc == 0x486ae7) {
            MEM16(0x502304) = pointer_x - MEM32(g_ecx + 0x56);
            MEM16(0x502308) = pointer_y - MEM32(g_ecx + 0x5a);
        }
        previous_pc = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        if (pc != RECOMP_RETADDR && pc - 0x400000u >= 0xc4ca0u && dos32_default_vector(pc) < 0)
            fail("Unexpected target %08x from %08x", pc, g_cur_func);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.00005 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

// The DOS32 host owns handles 0..63. Each movie gets an independent ISO cursor.
enum { FIRST_CD = 64 };
static SDL_IOStream *movies[8];

void close_files(void) {
    for (unsigned i = 0; i < SDL_arraysize(movies); ++i)
        if (movies[i])
            SDL_CloseIO(movies[i]);
}

static bool writable(const char *name) {
    if (!SDL_strncasecmp(name, "C:", 2))
        name += 2;
    if (*name == '\\')
        ++name;
    if (!strncmp(name, ".\\", 2))
        name += 2;
    if (!SDL_strcasecmp(name, "HEROES2.CFG") || !SDL_strcasecmp(name, "DATA\\STANDARD.HS") ||
        !SDL_strcasecmp(name, "DATA\\CAMPAIGN.HS"))
        return true;
    if (SDL_strncasecmp(name, "GAMES\\", 6))
        return false;
    name += 6;
    const char *ext = strrchr(name, '.');
    return ext && ext > name && ext - name <= 8 && !strpbrk(name, "\\/:") &&
           (!SDL_strncasecmp(ext, ".GM", 3) || !SDL_strncasecmp(ext, ".GX", 3)) &&
           ext[3] && strchr("123456Cc", ext[3]) && !ext[4];
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

int service(int n, dos32_regs *r) {
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255, al = r->eax & 255;
    unsigned slot = (uint16_t)r->ebx - FIRST_CD;
    uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    uint32_t count = r->rm ? (uint16_t)r->ecx : r->ecx;
    if (op == 0x56 || op == 0x5b)
        return error(r, 5);
    if (op == 0x3c || op == 0x3d || op == 0x41 || op == 0x43 || op == 0x4e || op == 0x3b) {
        const char *name = (const char *)dos32_mem(p);
        if (getenv("HOMM2_LOG"))
            fprintf(stderr, "%04x %s\n", (uint16_t)r->eax, name);
        // The Miles wrappers enter SOUND and immediately return to the root.
        if (op == 0x3b) {
            if (SDL_strcasecmp(name, ".\\SOUND") && strcmp(name, ".."))
                return error(r, 3);
            r->flags &= ~1u;
            return 1;
        }
        if (strstr(name, "..") || strchr(name, '/'))
            return error(r, 5);
        if (SDL_strncasecmp(name, "D:", 2)) {
            if ((op == 0x3c || op == 0x41) && !writable(name))
                return error(r, 5);
            if (op == 0x3d && (al & 3) && !writable(name))
                r->eax &= ~3u;
            return 0;
        }
        if ((op != 0x3d && op != 0x43) || (al & 3))
            return error(r, 5);
        name += 2;
        SDL_IOStream *file = disc_file(name + (*name == '\\'));
        if (!file)
            return error(r, 2);
        if (op == 0x43) {
            SDL_CloseIO(file);
            r->ecx = 1;
        } else {
            for (slot = 0; slot < SDL_arraysize(movies) && movies[slot]; ++slot) {
            }
            if (slot == SDL_arraysize(movies)) {
                SDL_CloseIO(file);
                return error(r, 4);
            }
            movies[slot] = file;
            r->eax = FIRST_CD + slot;
        }
    } else if (slot < SDL_arraysize(movies) && movies[slot]) {
        SDL_IOStream *file = movies[slot];
        if (op == 0x3e) {
            SDL_CloseIO(file);
            movies[slot] = NULL;
        } else if (op == 0x3f) {
            r->eax = (uint32_t)SDL_ReadIO(file, dos32_mem(p), count);
        } else if (op == 0x40)
            return error(r, 5);
        else if (op == 0x42) {
            int32_t offset = (r->ecx << 16) | (r->edx & 65535);
            Sint64 pos = SDL_SeekIO(file, offset, (SDL_IOWhence)al);
            if (pos < 0)
                return error(r, 25);
            r->eax = (uint16_t)pos;
            r->edx = (uint16_t)(pos >> 16);
        } else
            return 0;
    } else
        return 0;
    r->flags &= ~1u;
    return 1;
}

void fail(const char *format, ...) {
    va_list ap;
    va_start(ap, format);
    vfprintf(stderr, format, ap);
    va_end(ap);
    fputc('\n', stderr);
    exit(1);
}

SDL_IOStream *game_file(const char *name, const char *mode) {
    char path[1024];
    int n = SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name);
    if (n < 0 || (size_t)n >= sizeof path)
        return NULL;
    return SDL_IOFromFile(path, mode);
}

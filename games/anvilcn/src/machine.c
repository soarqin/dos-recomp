#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("ANVIL.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        if (pc >= 0x42e5b4 && pc < 0x43aae4) {
            uint32_t resume = MEM32(g_esp);
            g_esp += 4 + sos(pc, g_esp);
            pc = resume;
            continue;
        }
        g_cur_func = pc;
        pc = step(pc);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.0001 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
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
    if (SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name) >= (int)sizeof path)
        return NULL;
    return SDL_IOFromFile(path, mode);
}

static bool numbered(const char *name, const char *prefix) {
    size_t n = strlen(prefix);
    return !SDL_strncasecmp(name, prefix, n) && strlen(name + n) == 3 &&
           strspn(name + n, "0123456789") == 3;
}

static bool slot_file(const char *name, const char *prefix, const char *extension) {
    size_t n = strlen(prefix);
    return !SDL_strncasecmp(name, prefix, n) && SDL_isdigit(name[n]) &&
           SDL_isdigit(name[n + 1]) && !SDL_strcasecmp(name + n + 2, extension);
}

static bool writable(const char *name) {
    if (slot_file(name, "saves\\save", ".dat") || slot_file(name, "automaps\\auto", ".txt"))
        return true;
    return !SDL_strcasecmp(name, "data\\options.dat") || numbered(name, "work\\lev.") ||
           numbered(name, "work\\text.") || numbered(name, "work\\gsr\\gvt.");
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

// Watcom rejects handles >= 20 before issuing INT 21h. Allocate both
// local and ISO streams from the same pool, leaving 0..4 for DOS devices.
enum { FIRST = 5 };
static SDL_IOStream *files[20 - FIRST];

static int opened(dos32_regs *r, SDL_IOStream *file) {
    if (!file)
        return error(r, 2);
    for (unsigned i = 0; i < SDL_arraysize(files); ++i)
        if (!files[i]) {
            files[i] = file;
            r->eax = FIRST + i;
            r->flags &= ~1u;
            return 1;
        }
    SDL_CloseIO(file);
    return error(r, 4);
}

void close_files(void) {
    for (unsigned i = 0; i < SDL_arraysize(files); ++i)
        if (files[i])
            SDL_CloseIO(files[i]);
}

int service(int n, dos32_regs *r) {
    // The optional extended mouse driver answers 1 to this probe.
    // Report a standard two-button driver, used through INT 33h/0Ch.
    if (n == 0x33 && (uint16_t)r->eax == 0x53c1) {
        r->eax = 0;
        return 1;
    }
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255, al = r->eax & 255;
    uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    unsigned slot = (uint16_t)r->ebx - FIRST;
    if (op == 0x3e || op == 0x3f || op == 0x40 || op == 0x42) {
        if (slot >= SDL_arraysize(files))
            return 0;
        SDL_IOStream *file = files[slot];
        if (!file)
            return error(r, 6);
        if (op == 0x3e) {
            SDL_CloseIO(file);
            files[slot] = NULL;
        } else if (op == 0x3f) {
            unsigned count = r->rm ? (uint16_t)r->ecx : r->ecx;
            r->eax = (uint32_t)SDL_ReadIO(file, dos32_mem(p), count);
        } else if (op == 0x40) {
            unsigned count = r->rm ? (uint16_t)r->ecx : r->ecx;
            r->eax = (uint32_t)SDL_WriteIO(file, dos32_mem(p), count);
            if (r->eax != count)
                return error(r, 5);
        } else {
            int32_t offset = (r->ecx << 16) | (uint16_t)r->edx;
            Sint64 pos = SDL_SeekIO(file, offset, (SDL_IOWhence)al);
            if (pos < 0)
                return error(r, 25);
            r->eax = (uint16_t)pos;
            r->edx = (uint16_t)(pos >> 16);
        }
        r->flags &= ~1u;
        return 1;
    }
    if (op == 0x39) {
        // Disk output in the automap creates this directory on first use.
        if (SDL_strcasecmp((const char *)dos32_mem(p), "automaps"))
            return error(r, 5);
        char path[600];
        dos32_host_path("automaps", path, sizeof path);
        if (!SDL_CreateDirectory(path))
            return error(r, 5);
        r->flags &= ~1u;
        return 1;
    }
    if (op == 0x56 || op == 0x3b || op == 0x3a)
        return error(r, 5);
    if (op != 0x3c && op != 0x3d && op != 0x41 && op != 0x43 && op != 0x4e && op != 0x5b)
        return 0;
    const char *name = (const char *)dos32_mem(p);
    if (getenv("ANVIL_LOG"))
        fprintf(stderr, "%04x %s\n", r->eax & 65535, name);
    if (!SDL_strncasecmp(name, "D:", 2)) {
        name += 2;
        if (*name == '\\' || *name == '/')
            ++name;
        if ((op != 0x3d && op != 0x43) || (op == 0x43 && al))
            return error(r, 5);
        SDL_IOStream *disc = disc_file(name);
        if (!disc)
            return error(r, 2);
        if (op == 0x43) {
            SDL_CloseIO(disc);
            r->ecx = 0x21;
        } else {
            return opened(r, disc);
        }
        r->flags &= ~1u;
        return 1;
    }
    if (!SDL_strncasecmp(name, "C:", 2))
        name += 2;
    if (*name == '\\')
        ++name;
    if (!strncmp(name, ".\\", 2))
        name += 2;
    if (strpbrk(name, ":/") || *name == '\\' || strstr(name, ".."))
        return error(r, 5);
    if (op == 0x3d || (op == 0x3c && writable(name))) {
        char path[600];
        dos32_host_path(name, path, sizeof path);
        const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
        return opened(r, SDL_IOFromFile(path, mode));
    }
    if (op == 0x4e || (op == 0x43 && !al) || (op == 0x41 && writable(name)))
        return 0;
    return error(r, 5);
}

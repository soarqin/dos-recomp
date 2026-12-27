#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

static uint32_t caller;

uint32_t missing_pc(uint32_t pc) {
    fail("SC2000.EXE missing %08x from %08x esp=%08x", pc, caller, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    uint32_t mouse_if = pc == 0x46c7ee ? recomp_get_if() : 0;
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // Chain the timer interrupt to the saved BIOS vector.
        if (dos32_default_vector(pc) == 8) {
            uint32_t resume = MEM32(g_esp);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        caller = g_cur_func;
        g_cur_func = pc;
        uint32_t next = pc >= 0x441992 && pc <= 0x451439 ? audio_service(pc) : pc;
        pc = next == pc ? step(pc) : next;
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(0.00006);
        }
    }
    // The DOS mouse driver restores IF after the far callback returns.
    // MetaWINDOW disables interrupts while updating its software cursor.
    if (mouse_if)
        recomp_set_if(mouse_if);
    direction = df;
    fpu_cmp = cmp;
}

static bool writable(const char *name) {
    const char *ext = strrchr(name, '.');
    return ext && !SDL_strcasecmp(ext, ".SC2");
}

int service(int n, dos32_regs *r) {
    if (n == 0x2f && (uint16_t)r->eax == 0x1686) {
        r->eax &= ~0xffffu; // DPMI host available
        return 1;
    }
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255;
    if (op == 0x4e && g_cur_func == 0x4637de) {
        // Watcom passes the findfirst result buffer in EBX. Set the DTA
        // before the search just as its findnext wrapper does at 463805.
        // A previous search can have left the DTA in a retired stack frame.
        uint32_t ax = g_eax, dx = g_edx;
        g_eax = 0x1a00;
        g_edx = r->ebx;
        recomp_int(0x21);
        g_eax = ax;
        g_edx = dx;
    }
    if (op == 0x52 && r->rm) {
        // Startup walks the DOS memory control block chain via ES:[BX-2].
        // One free block covers the DPMI conventional arena before allocation.
        MEM16(0x7000) = 0x7ff;
        MEM8(0x7ff0) = 'Z';
        MEM16(0x7ff1) = 0;
        MEM16(0x7ff3) = 0x9700;
        r->es = 0x700;
        r->ebx = 2;
        r->flags &= ~1u;
        return 1;
    }
    if (op == 0x3b || op == 0x3c || op == 0x3d || op == 0x41 ||
        op == 0x5b || op == 0x43 || op == 0x4e) {
        const char *name = (const char *)dos32_mem(r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx);
        if (getenv("SC2000_LOG"))
            fprintf(stderr, "%08x %04x %s\n", g_cur_func, r->eax & 65535, name);
        if (name[0] && name[1] == ':')
            name += 2;
        if (*name == '\\')
            ++name;
        if (!strncmp(name, ".\\", 2))
            name += 2;
        if (op == 0x3b) {
            // DOS has only two directories here. Resolve the parent in the
            // guest, never by passing ".." through to the host filesystem.
            const char *dir = !*name || !strcmp(name, "..") ? "\\" :
                              !SDL_strcasecmp(name, "SCENARIO") ? "\\SCENARIO" : NULL;
            if (dir && !r->rm) {
                strcpy((char *)dos32_mem(0x7040), dir);
                r->edx = 0x7040;
                return 0;
            }
        }
        if (!SDL_strncasecmp(name, "SCENARIO\\", 9) && (op == 0x3d || op == 0x4e))
            name += 9;
        if (*name && !strpbrk(name, ":/\\") && !strstr(name, "..")) {
            if (op == 0x3d && !writable(name))
                r->eax &= ~3u;
            if (op == 0x3d || op == 0x4e || (op == 0x43 && !(r->eax & 255)) ||
                (op != 0x3b && writable(name)))
                return 0;
        }
    } else if (op != 0x39 && op != 0x3a && op != 0x4b && op != 0x56) {
        return 0;
    }
    r->flags |= 1;
    r->eax = 5;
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
    if (SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name) >= (int)sizeof path)
        return NULL;
    return SDL_IOFromFile(path, mode);
}

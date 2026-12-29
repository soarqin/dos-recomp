#include "port.h"
#include "dos_paths.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[HIT_COUNT];
unsigned last_hit;
#endif

static uint32_t previous;

uint32_t missing_pc(uint32_t pc) {
    fail("JA.EXE missing %08x from %08x esp=%08x", pc, previous, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        if (pc >= 0x47c602 && pc < 0x4812c7 && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        previous = g_cur_func;
        g_cur_func = pc;
        pc = dispatch_block(pc);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.0001 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

// JA waits for two horizontal blanking intervals per mode 13h pixel row
// at 4693CE. Keep the runtime's vertical retrace and expose bit 0 between
// retraces too. Otherwise a scanline wait costs a full display frame.
uint8_t ja_in8(uint32_t port) {
    uint8_t status = recomp_in8(port);
    if (port == 0x3da && !(status & 8)) {
        double lines = dos32_time() * (70.0 * 449);
        if (lines - (uint64_t)lines >= 0.8)
            status |= 1;
    }
    return status;
}

static bool writable(const char *name) {
    return !SDL_strcasecmp(name, "REPLAY.REC") || !SDL_strcasecmp(name, "DAY.SAV") ||
           !SDL_strcasecmp(name, "OFFICE.SAV") || !SDL_strcasecmp(name, "QUICK.SAV") ||
           (strlen(name) == 9 && !SDL_strncasecmp(name, "GAME", 4) &&
            SDL_isdigit(name[4]) && !SDL_strcasecmp(name + 5, ".SAV")) ||
           (strlen(name) == 9 && !SDL_strncasecmp(name, "SEC", 3) &&
            SDL_isdigit(name[3]) && SDL_isdigit(name[4]) && !SDL_strcasecmp(name + 5, ".TMP"));
}

int service(int n, dos32_regs *r) {
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255;
    if (op == 0x3c || op == 0x3d || op == 0x41 || op == 0x5b || op == 0x43 || op == 0x4e) {
        const char *name = (const char *)dos32_mem(r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx);
        if (getenv("JA_LOG"))
            fprintf(stderr, "%08x %04x %s\n", g_cur_func, r->eax & 65535, name);
        if (name[0] && name[1] == ':')
            name += 2;
        if (*name == '\\')
            ++name;
        if (!strpbrk(name, ":/") && *name != '\\' && !strstr(name, "..")) {
            if (op == 0x3d && !writable(name))
                r->eax &= ~3u;
            if (op == 0x3d || op == 0x4e || op == 0x43 || writable(name))
                return 0;
        }
    } else if (op != 0x39 && op != 0x3a && op != 0x3b && op != 0x56) {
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
    return dos_open_file(name, mode);
}

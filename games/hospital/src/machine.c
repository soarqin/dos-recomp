#include "port.h"
#include "dos_paths.h"
#include "step.h"
#include <stdarg.h>

int pointer_x = -1, pointer_y;
static uint32_t previous_pc;
int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("HOSPITAL.EXE missing %08x from %08x esp=%08x", pc, previous_pc, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    // The extender's INT 33h callback thunk pushes a flags word for the
    // Watcom interrupt procedure. dos32 supplies a far return frame.
    if (pc == 0x49b718) {
        g_esp -= 4;
        MEM32(g_esp) = MEM32(g_esp + 4);
        MEM32(g_esp + 4) = MEM32(g_esp + 8);
        MEM32(g_esp + 8) = 2 | recomp_get_if();
    }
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
        if (pc >= 0x4a0200 && pc < 0x4d2000 && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        // The callback converts cumulative mickeys to movement. Use the SDL
        // pixel position before the game's confinement and cursor redraw.
        if (pc == 0x49ba0e && pointer_x >= 0) {
            MEM32(0x588f00) = pointer_x - MEM32(0x598f64);
            MEM32(0x588f04) = pointer_y - MEM32(0x598f68);
        }
        // Advance the test clock once per iteration of the 40 ms delay loop.
        if (pc == 0x401bc6 && dos32_virtual_clock)
            dos32_advance(0.004);
        previous_pc = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        if (pc != RECOMP_RETADDR && pc - 0x400000u >= 0xecea0u && dos32_default_vector(pc) < 0)
            fail("Unexpected target %08x from %08x", pc, g_cur_func);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.00005 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

static int error(dos32_regs *r) {
    r->eax = 5;
    r->flags |= 1;
    return 1;
}

static bool writable(const char *name) {
    if (!SDL_strncasecmp(name, "C:", 2))
        name += 2;
    if (*name == '\\' || *name == '/')
        ++name;
    if (SDL_strncasecmp(name, "SAVE", 4) || (name[4] != '\\' && name[4] != '/'))
        return false;
    name += 5;
    const char *ext = strchr(name, '.');
    return ext && ext > name && ext - name <= 8 && !strpbrk(name, "\\/:") &&
           (!SDL_strcasecmp(name, "HISCORE.DAT") || !SDL_strcasecmp(ext, ".HDT") ||
            ((ext[1] == 'h' || ext[1] == 'H') && ext[2] && strlen(ext) <= 4 &&
             !ext[2 + strspn(ext + 2, "0123456789")]));
}

int service(int n, dos32_regs *r) {
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255;
    if (op == 0x56 || op == 0x39 || op == 0x3a)
        return error(r);
    if (op == 0x3c || op == 0x3d || op == 0x41 || op == 0x43 || op == 0x4e ||
        op == 0x3b || op == 0x5b) {
        uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
        const char *name = (const char *)dos32_mem(p);
        if (getenv("HOSPITAL_FILES"))
            fprintf(stderr, "%04x %s\n", (uint16_t)r->eax, name);
        if (strstr(name, ".."))
            return error(r);
        if ((op == 0x3c || op == 0x41 || op == 0x5b) && !writable(name))
            return error(r);
        if (op == 0x3d && (r->eax & 3) && !writable(name))
            r->eax &= ~3u;
    }
    return 0;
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

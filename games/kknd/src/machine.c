#include "port.h"
#include "dos_paths.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
static uint32_t previous_pc;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("KKND.EXE missing %08x from %08x esp=%08x", pc, previous_pc, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // The only commands sent here are EDh (set keyboard LEDs) and
        // its mask. Acknowledge both without changing host lock keys.
        if (pc == 0x444a94) {
            g_eax = (g_eax & 0xffff0000) | 1;
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        if (dos32_default_vector(pc) >= 0) {
            uint32_t resume = MEM32(g_esp);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        if (pc >= 0x462dd9 && pc < 0x464830) {
            uint32_t resume = MEM32(g_esp);
            sos(pc);
            g_esp += 4;
            pc = resume;
            continue;
        }
        previous_pc = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        // A transparent span branches for each pixel. Poll the timer between
        // spans so the simulated VGA scan does not outrun the renderer.
        while ((pc >= 0x457fce && pc <= 0x457ffb) ||
               (pc >= 0x45784c && pc <= 0x45785f) ||
               (pc >= 0x45787a && pc <= 0x45788d))
            pc = page_457(pc);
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
    return dos_open_file(name, mode);
}

static bool writable(const char *name) {
    if (!SDL_strcasecmp(name, "kknd.sve") || !SDL_strcasecmp(name, "kknd.cfg") ||
        !SDL_strcasecmp(name, "save.lst"))
        return true;
    if (SDL_strncasecmp(name, "game", 4))
        return false;
    size_t digits = strspn(name + 4, "0123456789");
    return (digits == 1 || (digits == 2 && name[4] == '1')) &&
           !SDL_strcasecmp(name + 4 + digits, ".sav");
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
    unsigned ax = (uint16_t)r->eax;
    if (n == 0x31 && (ax == 0xff00 || ax == 0xfff9))
        return error(r, 0x8001); // No vendor-specific DPMI extensions.
    if (n == 0x10 && ax == 0x4f08) {
        r->eax = 0x014f; // Refuse the request for an eight-bit DAC.
        r->ebx = 6 << 8; // VGA DAC stays at six bits per component.
        return 1;
    }
    if (n == 0x2f && ax == 0x7a00) {
        r->eax = 0; // IPX absent
        return 1;
    }
    // NETZ checks the true DOS version even for a single-player game.
    if (n == 0x21 && ax == 0x3306) {
        r->ebx = 6;
        r->edx = 0;
        r->flags &= ~1u;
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
    if (op == 0x3b && !SDL_strcasecmp((const char *)dos32_mem(p), "C:\\KKND")) {
        r->flags &= ~1u;
        return 1;
    }
    if (op == 0x39 || op == 0x56 || op == 0x3b || op == 0x3a)
        return error(r, 5);
    if (op != 0x3c && op != 0x3d && op != 0x41 && op != 0x43 && op != 0x4e && op != 0x5b)
        return 0;
    const char *name = (const char *)dos32_mem(p);
    if (getenv("KKND_LOG"))
        fprintf(stderr, "%04x %s\n", r->eax & 65535, name);
    // The installer put a binary locator at the root of C: and the text
    // display settings under C:\KKND. Only the latter is a local file.
    if (!SDL_strcasecmp(name, "C:\\KKND.CFG")) {
        static const char locator[] = "D\0\7C:\\KKND";
        if (op != 0x3d)
            return error(r, 5);
        return opened(r, SDL_IOFromConstMem(locator, sizeof locator - 1));
    }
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
    if (!SDL_strncasecmp(name, "C:\\KKND\\", 8))
        name += 8;
    else if (!SDL_strncasecmp(name, "C:", 2))
        name += 2;
    if (*name == '\\')
        ++name;
    if (!strncmp(name, ".\\", 2))
        name += 2;
    if (strpbrk(name, ":/") || *name == '\\' || strstr(name, ".."))
        return error(r, 5);
    if (op == 0x3d || (op == 0x3c && writable(name))) {
        if (op == 0x3d && !SDL_strcasecmp(name, "thevoice.cfg")) {
            // SOS reads eight little-endian words for the card, port, IRQ,
            // DMA and four format IDs. Advertise 16-bit stereo only.
            static const uint8_t card[16] = {1, 0, 0x20, 2, 5, 0, 5, 0, 1};
            return opened(r, SDL_IOFromConstMem(card, sizeof card));
        }
        char path[600];
        dos32_host_path(name, path, sizeof path);
        const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
        return opened(r, SDL_IOFromFile(path, mode));
    }
    if (op == 0x4e || (op == 0x43 && !al) || (op == 0x41 && writable(name)))
        return 0;
    return error(r, 5);
}

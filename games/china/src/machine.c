#include "port.h"
#include "dos_paths.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

static uint32_t caller;

uint32_t missing_pc(uint32_t pc) {
    fail("CHINA.EXE missing %08x from %08x esp=%08x", pc, caller, g_esp);
    return 0;
}

// The menu polls INT 33h/5 at 408354h. The shared driver supplies the
// current state, while CHINA also needs the count since its previous poll.
static struct ButtonEvent {
    uint16_t count, x, y;
} buttons[3][2];
static uint16_t down;

void run_guest(uint32_t pc) {
    if (pc == 0x4085f4) {
        down = g_ebx;
        for (unsigned i = 0; i < 6; ++i) {
            if (g_eax & (2u << i)) {
                struct ButtonEvent *event = &buttons[i / 2][i % 2];
                ++event->count;
                event->x = g_ecx;
                event->y = g_edx;
            }
        }
    }
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // IRQ0 ends in a far jump to the BIOS timer saved at 4312AAh.
        if (dos32_default_vector(pc) == 8) {
            uint32_t resume = MEM32(g_esp);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        if (pc >= 0x435000 && pc < 0x438A00 && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        caller = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        dos32_on_poll = NULL;
        // The single CMP/JG delay loop only reads the IRQ0 counter.
        // After one taken back edge no state can change until the poll.
        if (++g_backedges == 512 || (pc == 0x402808 && pc == g_cur_func)) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.0001 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

static SDL_IOStream *files[64];

void close_files(void) {
    for (unsigned i = 5; i < SDL_arraysize(files); ++i)
        if (files[i]) {
            SDL_CloseIO(files[i]);
            files[i] = NULL;
        }
}

static bool writable(const char *name) {
    return !SDL_strcasecmp(name, "SAVE\\SAVE.DAT") ||
           (strlen(name) == 15 && !SDL_strncasecmp(name, "SAVE\\SAVE-", 10) &&
            SDL_isdigit(name[10]) && !SDL_strcasecmp(name + 11, ".DAT"));
}

static bool resource(const char *name) {
    return *name && *name != '\\' && !strpbrk(name, "/:") && !strstr(name, "..");
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

// INT 16h and DOS direct reads can sleep without executing another
// compiled block. Advance replay time while waiting for the next key.
static void keyboard_wait(void) {
    dos32_on_poll = NULL;
    dos32_advance(1.0 / 70);
    dos32_on_poll = keyboard_wait;
}

// CHINA flips the display between scanlines 0 and 512 in mode 101h.
// Keep the second page in sync as the DOS driver banks out its window.
// The shared renderer already reads the first page, including its live bank.
static uint8_t back[5][65536];
static unsigned bank;
static bool second;

int china_frame(uint32_t *out, int maxw, int maxh, int *w, int *h) {
    if (!second || dos32_video_mode() != 0x101)
        return dos32_frame(out, maxw, maxh, w, h);
    if (maxw < 640 || maxh < 480)
        return 0;
    uint32_t palette[256];
    dos32_palette(palette);
    *w = 640;
    *h = 480;
    for (unsigned i = 0; i < 5; ++i) {
        const uint8_t *pixels = bank == i + 5 ? dos32_mem(0xa0000) : back[i];
        unsigned count = SDL_min(65536u, 640 * 480 - i * 65536u);
        for (unsigned j = 0; j < count; ++j)
            *out++ = palette[pixels[j]];
    }
    return 1;
}

int service(int n, dos32_regs *r) {
    if (n == 0x10) {
        switch ((uint16_t)r->eax) {
        case 0x4f02:
            bank = 0;
            second = false;
            memset(back, 0, sizeof back);
            break;
        case 0x4f05:
            if (!(r->ebx & 0xff00)) {
                if (bank >= 5 && bank < 10)
                    memcpy(back[bank - 5], dos32_mem(0xa0000), 65536);
                bank = (uint16_t)r->edx;
            }
            break;
        case 0x4f07:
            if (!(r->ebx & 1))
                second = (uint16_t)r->edx == 512;
            break;
        }
    }
    if (n == 0x33) {
        uint16_t fn = r->eax, index = r->ebx;
        if (fn == 0 || fn == 0x21) {
            memset(buttons, 0, sizeof buttons);
            down = 0;
        }
        if ((fn == 5 || fn == 6) && index < 3) {
            struct ButtonEvent *event = &buttons[index][fn - 5];
            r->eax = down;
            r->ebx = event->count;
            r->ecx = event->x;
            r->edx = event->y;
            event->count = 0;
            return 1;
        }
    }
    unsigned ah = (r->eax >> 8) & 255;
    if (dos32_virtual_clock && ((n == 0x16 && (ah == 0 || ah == 0x10)) ||
                                (n == 0x21 && (ah == 7 || ah == 8))))
        dos32_on_poll = keyboard_wait;
    if (n == 0x1c) // No user timer installed yet.
        return 1;
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255, al = r->eax & 255, h = r->ebx & 65535;
    uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    const char *name = (const char *)dos32_mem(p);
    SDL_IOStream *file = h < SDL_arraysize(files) ? files[h] : NULL;
    uint32_t count = r->rm ? (uint16_t)r->ecx : r->ecx;
    if (op == 0x3c || op == 0x3d || op == 0x41) {
        if (!SDL_strncasecmp(name, "C:\\", 3) || !SDL_strncasecmp(name, "D:\\", 3))
            name += 3;
        while (*name == '\\')
            ++name;
        if (!strncmp(name, ".\\", 2))
            name += 2;
    }
    switch (op) {
    case 0x37: // DOS command switch character.
        if (al)
            return error(r, 1);
        r->eax &= ~255u;
        r->edx = (r->edx & ~255u) | '/';
        break;
    case 0x39:
    case 0x3a:
    case 0x3b:
    case 0x56:
    case 0x5b:
        return error(r, 5);
    case 0x41: {
        char path[1024];
        if (!writable(name) || !dos_local_path(path, sizeof path, name) || !SDL_RemovePath(path))
            return error(r, 5);
        break;
    }
    case 0x3c:
    case 0x3d: {
        for (h = 5; h < SDL_arraysize(files) && files[h]; ++h) {
        }
        if (h == SDL_arraysize(files))
            return error(r, 4);
        if (getenv("CHINA_LOG"))
            fprintf(stderr, "open %s %x\n", name, r->eax);
        if (!resource(name) || (op == 0x3c && !writable(name)))
            return error(r, 5);
        const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
        file = game_file(name, mode);
        if (!file)
            return error(r, 2);
        files[h] = file;
        r->eax = h;
        break;
    }
    case 0x3e:
    case 0x3f:
    case 0x40:
    case 0x42:
        if (h <= 4)
            return 0;
        if (!file)
            return error(r, 6);
        if (op == 0x3e) {
            SDL_CloseIO(file);
            files[h] = NULL;
        } else if (op == 0x3f) {
            r->eax = (uint32_t)SDL_ReadIO(file, dos32_mem(p), count);
        } else if (op == 0x40) {
            r->eax = (uint32_t)SDL_WriteIO(file, dos32_mem(p), count);
            if (r->eax != count)
                return error(r, 5);
        } else {
            int32_t offset = (r->ecx << 16) | (r->edx & 65535);
            Sint64 pos = SDL_SeekIO(file, offset, (SDL_IOWhence)al);
            if (pos < 0)
                return error(r, 25);
            r->eax = (uint16_t)pos;
            r->edx = (uint16_t)(pos >> 16);
        }
        break;
    default:
        return 0;
    }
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
    return dos_open_file(name, mode);
}

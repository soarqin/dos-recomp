#define DOS_DSP_F2
#include "bios_keyboard.h"
#include "dos_xms.h"

enum { FM, START, TITLE, FOOTBALL };

static unsigned voice_status, sample, sample_length;
static unsigned long long repeat_at;
static void sound_write(unsigned, uint8_t);

#define DOS_DMA_24BIT
static uint8_t dma_read(unsigned addr) {
    if ((addr >> 16) == 0x10 && (addr & 65535) < sample_length)
        return memory[sample + (addr & 65535)];
    return memory[addr & 0xfffff];
}

static void crowd(void) {
    // A virtual DMA page keeps the loop contiguous across a 64 KiB boundary.
    unsigned count = sample_length - 1;
    sound_write(0x0a, 5);
    sound_write(0x0c, 0);
    sound_write(0x83, 0x10);
    sound_write(2, 0);
    sound_write(2, 0);
    sound_write(3, count);
    sound_write(3, count >> 8);
    sound_write(0x0a, 1);
    sound_write(0x22c, 0x40);
    sound_write(0x22c, memory[sample - 2]);
    sound_write(0x22c, 0x14);
    sound_write(0x22c, count);
    sound_write(0x22c, count >> 8);
    repeat_at = elapsed + sample_length * (256 - memory[sample - 2]);
}

// The supplied CT-VOICE requires the external CTMMSYS$ device. Implement
// the calls used by the game at its far driver entry.
static void voice(CPU *c) {
    unsigned addr = seg_off(c->es, c->di);
    LOG("voice %u %04x %x\n", c->bx, c->ax, addr);
    switch (c->bx) {
    case 1:
    case 2:
    case 3:
    case 4:
    case 19:
        break;
    case 5:
        voice_status = addr;
        break;
    case 6:
        if (addr + 16 > MEM_SIZE)
            fail("Invalid voice block");
        if (memory[addr] == 6)
            addr += 6;
        if (memory[addr] != 1 || memory[addr + 5])
            fail("Unsupported VOC block at %x", addr);
        sample = addr + 6;
        sample_length = (mem_read32(c, addr >> 4, addr & 15) >> 8) - 2;
        if (!sample_length || sample_length > 65536 || sample + sample_length > MEM_SIZE)
            fail("Invalid VOC length");
        crowd();
        if (voice_status && voice_status + 1 < MEM_SIZE)
            memory[voice_status] = 1;
        break;
    case 8:
    case 9:
        repeat_at = 0;
        sound_write(0x0a, 5);
        if (voice_status && voice_status + 1 < MEM_SIZE)
            memory[voice_status] = 0;
        break;
    default:
        fail("Unexpected voice function %u", c->bx);
    }
    c->ax = 0;
    c->ip = pop16(c);
    c->cs = pop16(c);
}

static int code_module(CPU *c) {
    if (repeat_at && elapsed >= repeat_at)
        crowd();
    if (module >= TITLE) {
        unsigned ds = module == TITLE ? 0x1d18 : 0x5308;
        if (c->ip == 0 && c->cs == mem_read16(c, ds, 0xb0) && c->cs >= 0x400 &&
            seg_off(c->cs, 0) + 12 < MEM_SIZE && !memcmp(memory + seg_off(c->cs, 3), "CT-VOICE", 8))
            voice(c);
        // Creative's DMA probe records one ADC byte to the stack. Supply
        // unsigned silence and raise the configured Sound Blaster IRQ.
        if (c->ip == 0x3f1 && c->cs == (module == TITLE ? 0x10b7 : 0x3f1c)) {
            mem_write8(c, c->ss, c->bp + 4, 0x80);
            sound_write(0x22c, 0xf2);
        }
    }
    static unsigned long long next_tick = 54925;
    if (elapsed >= next_tick) {
        mem_write32(&cpu, 0x40, 0x6c, elapsed / 54925);
        next_tick += 54925;
    }
    return c->cs == images[FM].base ? FM : module;
}

static bool allow_path(char *path) {
    char *slash = strchr(path, '\\');
    if (slash)
        *slash = '/';
    // Player management constructs padded DOS 8.3 names such as "JJ      .GMP".
    char *dot = strrchr(path, '.');
    if (dot) {
        char *end = dot;
        while (end > path && end[-1] == ' ')
            --end;
        memmove(end, dot, strlen(dot) + 1);
    }
    return !strstr(path, "..") && !strpbrk(path, ":\\") && !SDL_strncasecmp(path, "GAME", 4) &&
           (slash = strchr(path, '/')) && !strchr(slash + 1, '/');
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "GAMESAVE/FC96SAVE.", 18) && path[18] >= 'A' &&
           path[18] <= 'L' && !path[19];
}

static unsigned dta;

static void start_image(int id) {
    static const char *names[] = {"INITMEM.COM", "START.EXE", "TITLE.EXE", "FOOTBALL.EXE"};
    static const char env[] = "BLASTER=A220 I5 D1 T4\0" "87=N\0\0\1\0C:\\FC96\\";
    cpu.ip = id ? 0 : 0x100;
    cpu.ds = cpu.es = psp = id ? 0x3f0 : 0x200;
    if (id == FM) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        mem_write32(&cpu, 0, 0x200, 0);
    }
    dta = seg_off(psp, 0x80);
    block_count = mouse_mask = 0;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    memcpy(memory + 0x1800, env, sizeof env);
    strcpy((char *)memory + 0x1800 + sizeof env - 1, names[id]);
    mem_write8(&cpu, psp, 0x81, 13);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (module == FOOTBALL) {
        quit = 1;
        return;
    }
    for (int h = 5; h < 64; ++h)
        if (handles[h]) {
            SDL_CloseIO(handles[h]);
            handles[h] = NULL;
        }
    cpu_init(c);
    c->mem = memory;
    memset(memory + 0x3f00, 0, 0xa0000 - 0x3f00);
    load(module + 1);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x07:
    case 0x08:
        c->ah = 0;
        bios_keyboard(c, 0x16);
        c->ah = 0;
        return true;
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        c->al = 0;
        return true;
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c) ? 0xff : 0;
        return true;
    case 0x2a:
        c->cx = 1996;
        c->dh = c->dl = c->al = 1;
        return true;
    case 0x1a:
        dta = seg_off(c->ds, c->dx);
        return true;
    case 0x2f:
        c->es = dta >> 4;
        c->bx = dta & 15;
        return true;
    case 0x4f:
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    case 0x4e:
    case 0x43: {
        if (c->ah == 0x43 && c->al)
            return false;
        unsigned addr = seg_off(c->ds, c->dx);
        char path[64];
        if (addr > MEM_SIZE - sizeof path)
            return false;
        memcpy(path, memory + addr, sizeof path);
        path[63] = 0;
        SDL_IOStream *file = !strstr(path, "..") && allow_path(path) ? game_file(path, "rb") : NULL;
        LOG("stat %s %d\n", path, file != NULL);
        if (file) {
            if (c->ah == 0x4e) {
                if (dta > MEM_SIZE - 43)
                    fail("Invalid DOS transfer area");
                memset(memory + dta, 0, 43);
                memory[dta + 21] = 0x20;
                mem_write32(c, dta >> 4, (dta & 15) + 26, SDL_GetIOSize(file));
                SDL_strlcpy((char *)memory + dta + 30, strrchr(path, '/') + 1, 13);
                c->ax = 0;
            }
            SDL_CloseIO(file);
            c->cx = 0x20;
        } else {
            c->flags |= FLAG_CF;
            c->ax = 2;
        }
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 2;
        return true;
    case 0x52:
        // The audio library finds the process environment through the final MCB.
        c->es = 0x170;
        c->bx = 2;
        mem_write16(c, c->es, 0, psp - 1);
        mem_write8(c, psp - 1, 0, 'Z');
        mem_write16(c, psp - 1, 1, psp);
        return true;
    case 0x58:
    case 0x67:
        c->ax = 0;
        return true;
    }
    return false;
}

static bool bios_service(CPU *c) {
    if (c->ip != 0x4310)
        return false;
    if (c->ah == 10 && (c->dx >= SDL_arraysize(blocks_xms) || !blocks_xms[c->dx].size)) {
        // The Borland cleanup list includes unallocated handles.
        c->ax = 0;
        c->bl = 0xa2;
    } else if (c->ah == 0x0f) {
        // FC96 grows its XMS workspace before snapshotting a modal dialog.
        unsigned h = c->dx, size = (unsigned)c->bx * 1024;
        if (h >= SDL_arraysize(blocks_xms) || !blocks_xms[h].size)
            fail("Invalid resize handle %u", h);
        unsigned start = blocks_xms[h].start, end = start + blocks_xms[h].size;
        unsigned top = end;
        for (unsigned i = 1; i < SDL_arraysize(blocks_xms); ++i)
            if (blocks_xms[i].size)
                top = SDL_max(top, blocks_xms[i].start + blocks_xms[i].size);
        if (size > XMS_SIZE - start - (top - end)) {
            c->ax = 0;
            c->bl = 0xa0;
        } else {
            memmove(extended + start + size, extended + end, top - end);
            for (unsigned i = 1; i < SDL_arraysize(blocks_xms); ++i)
                if (blocks_xms[i].size && blocks_xms[i].start >= end)
                    blocks_xms[i].start = blocks_xms[i].start - end + start + size;
            blocks_xms[h].size = size;
            c->ax = 1;
            c->bl = 0;
        }
    } else
        xms(c);
    c->ip = pop16(c);
    c->cs = pop16(c);
    return true;
}

static void video_bios(CPU *);
static unsigned bank61;

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x10 || c->ah != 0x4f)
        return false;
    uint16_t at = c->di;
    if (c->al == 0) {
        mem_write32(c, c->es, at, 0x41534556);
        mem_write16(c, c->es, at + 4, 0x102);
        mem_write16(c, c->es, at + 18, 8);
    } else if (c->al == 1 && c->cx == 0x101) {
        mem_write16(c, c->es, at, 0x1b);
        mem_write16(c, c->es, at + 2, 7);
        mem_write16(c, c->es, at + 4, 64);
        mem_write16(c, c->es, at + 6, 64);
        mem_write16(c, c->es, at + 8, 0xa000);
        mem_write16(c, c->es, at + 16, 640);
        mem_write16(c, c->es, at + 18, 640);
        mem_write16(c, c->es, at + 20, 480);
        mem_write8(c, c->es, at + 24, 1);
        mem_write8(c, c->es, at + 25, 8);
        mem_write8(c, c->es, at + 27, 4);
    } else if (c->al == 2 && c->bx == 0x101) {
        // Mode 101h uses the host's 640x480 indexed, banked framebuffer.
        c->ax = 0x61;
        video_bios(c);
    } else if (c->al == 5 && c->bx == 0 && c->dx < 8) {
        bank61 = c->dx;
    } else {
        c->ax = 0x014f;
        return true;
    }
    c->ax = 0x004f;
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if ((n >= 0x34 && n <= 0x3e) || n == 0x80) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    switch (n) {
    case 0x11:
        c->ax = 0;
        return true;
    case 0x16:
        if (c->ah == 2) {
            c->al = mem_read8(c, 0x40, 0x17);
            return true;
        }
        return bios_keyboard(c, n);
    case 0x1a:
        c->cx = (elapsed / 54925) >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    case 0x2f:
        if (c->ax == 0x4300) {
            c->al = 0x80;
            return true;
        }
        if (c->ax == 0x4310) {
            c->es = 0xf000;
            c->bx = 0x4310;
            return true;
        }
    }
    return false;
}

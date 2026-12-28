#include "bios_keyboard.h"
#include "tails.h"
#define xms dos_xms
#include "dos_xms.h"
#undef xms

static bool video_address(CPU *c, unsigned field, unsigned size, unsigned *addr) {
    unsigned offset = c->si + field;
    if (mem_read16(c, c->ds, offset))
        return false;
    uint32_t ptr = mem_read32(c, c->ds, offset + 2);
    *addr = seg_off(ptr >> 16, ptr);
    return *addr >= 0xa0000 && *addr < 0xb0000 && size <= 0xb0000 - *addr;
}

void xms(CPU *c) {
    // MAIN saves and restores VGA planes through XMS, including the title
    // page flip at 0671:01C7 and rectangular menu backgrounds.
    if (c->ah == 11) {
        unsigned size = mem_read32(c, c->ds, c->si);
        unsigned addr;
        if (video_address(c, 4, size, &addr)) {
            for (unsigned i = 0; i < size; ++i)
                memory[addr + i] = mem_read8_at(c, addr + i);
        }
        bool restore = video_address(c, 10, size, &addr);
        dos_xms(c);
        if (restore && c->ax)
            for (unsigned i = 0; i < size; ++i)
                mem_write8_at(c, addr + i, memory[addr + i]);
        return;
    }
    dos_xms(c);
}

#define DOS_TICKS_PER_MS 20
#define DOS_IRQ0_EOI
#define DOS_REQUIRE_MPU
#define VGA_EGA_PALETTE
#define DOS_PORT_READ macross_in

// CTMIDI16 times its detection loop against the AT refresh toggle.
static bool macross_in(uint16_t port, uint8_t *value) {
    if (port != 0x61)
        return false;
    *value = ((elapsed / 15) & 1) << 4;
    return true;
}

static bool mpu_present;
static uint16_t driver_cs;

static bool allow_path(char *path) {
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "MACROSS", 7) && SDL_isdigit(path[7]) &&
           !SDL_strcasecmp(path + 8, ".SAV");
}

static int code_module(CPU *c) {
    if (driver_cs && c->cs == driver_cs)
        return 2;
    if (!c->ip && c->cs >= heap && c->cs < 0xa000 &&
        !memcmp(memory + c->cs * 16, images[2].data, images[2].size)) {
        driver_cs = c->cs;
        LOG("driver 2 at %04x\n", driver_cs);
        return 2;
    }
    return module;
}

static void start_image(int id) {
    psp = images[id].base - 16;
    cpu.ds = cpu.es = psp;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    memcpy(memory + psp * 16 + 128, tails[id], 128);
    mpu_present = true;
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d status %02x\n", module, c->al);
    quit = 1;
}

static void resolve_name(char *name);
static unsigned dta;

// MAIN uses FindFirst for resource sizes and for the ten save slots. Display the
// DOS date and time. Use a fixed file timestamp during deterministic replay.
static void find_file(CPU *c) {
    unsigned addr = seg_off(c->ds, c->dx);
    char name[64] = {0};
    SDL_PathInfo info;
    if (addr + 13 > MEM_SIZE || dta + 43 > MEM_SIZE)
        goto missing;
    memcpy(name, memory + addr, 13);
    if (!memchr(name, 0, 13) || !*name || !allow_path(name) || strstr(name, ".."))
        goto missing;
    resolve_name(name);
    if (!SDL_GetPathInfo(name, &info) || info.type != SDL_PATHTYPE_FILE)
        goto missing;
    uint16_t time = 0, date = 0x1e21;
    SDL_DateTime dt;
    if (!headless && SDL_TimeToDateTime(info.modify_time, &dt, true)) {
        time = (dt.hour << 11) | (dt.minute << 5) | (dt.second / 2);
        date = (SDL_clamp(dt.year - 1980, 0, 127) << 9) | (dt.month << 5) | dt.day;
    }
    memory[dta + 21] = 0x20;
    mem_write16(c, dta >> 4, (dta & 15) + 22, time);
    mem_write16(c, dta >> 4, (dta & 15) + 24, date);
    mem_write32(c, dta >> 4, (dta & 15) + 26, (uint32_t)info.size);
    SDL_strlcpy((char *)memory + dta + 30, name, 13);
    return;
missing:
    c->flags |= FLAG_CF;
    c->ax = 18;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 2:
        LOG("%c", c->dl);
        return true;
    case 0x1a:
        dta = seg_off(c->ds, c->dx);
        return true;
    case 0x4e:
        find_file(c);
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x4310) {
        c->es = 0xf000;
        c->bx = 0x4310;
        return true;
    }
    return bios_keyboard(c, n);
}

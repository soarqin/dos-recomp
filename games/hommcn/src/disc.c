#include "port.h"
#include "cpu.h"
#include "cdrom.h"

// DOS32 owns handles 0..63. Keep the ISO streams in a separate range.
enum { FIRST_CD = 64 };
static SDL_IOStream *streams[16];
static unsigned opens;
static Uint64 bytes;

void mount_disc(void) {
    SDL_IOStream *file = game_file("CD/HEROES.iso", "rb");
    if (!file || !cd_mount(file))
        fail("Missing or invalid CD/HEROES.iso");
    SDL_CloseIO(file);
    file = cd_open("HEROES/SOUND/HEROES01.62S");
    if (!file || SDL_GetIOSize(file) != 10337468)
        fail("Wrong disc in CD/HEROES.iso");
    SDL_CloseIO(file);
}

void close_disc(FILE *trace) {
    if (trace)
        fprintf(trace, "disc D: opens=%u bytes=%" SDL_PRIu64 "\n", opens, bytes);
    for (unsigned j = 0; j < SDL_arraysize(streams); ++j)
        if (streams[j])
            SDL_CloseIO(streams[j]);
    SDL_free(cd_image);
}

static int error_result(dos32_regs *r, unsigned code) {
    r->flags |= 1;
    r->eax = code;
    return 1;
}

int disc_io(dos32_regs *r) {
    unsigned op = (r->eax >> 8) & 255, slot = (uint16_t)r->ebx - FIRST_CD;
    uint32_t ptr = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    if (op == 0x3d || op == 0x43) {
        const char *name = (const char *)dos32_mem(ptr);
        if (SDL_strncasecmp(name, "D:", 2))
            return 0;
        name += 2;
        if (*name == '\\' || *name == '/')
            ++name;
        if ((op == 0x43 && (uint8_t)r->eax) || (op == 0x3d && (r->eax & 3)))
            return error_result(r, 5);
        SDL_IOStream *s = cd_open(name);
        if (!s)
            return error_result(r, 2);
        if (op == 0x43) {
            SDL_CloseIO(s);
            r->ecx = 0x21;
        } else {
            for (slot = 0; slot < SDL_arraysize(streams) && streams[slot]; ++slot) {
            }
            if (slot == SDL_arraysize(streams)) {
                SDL_CloseIO(s);
                return error_result(r, 4);
            }
            streams[slot] = s;
            r->eax = FIRST_CD + slot;
            opens++;
        }
    } else {
        if (slot >= SDL_arraysize(streams) || !streams[slot])
            return 0;
        SDL_IOStream *s = streams[slot];
        switch (op) {
        case 0x3e:
            SDL_CloseIO(s);
            streams[slot] = NULL;
            break;
        case 0x3f: {
            uint32_t n = r->rm ? (uint16_t)r->ecx : r->ecx;
            if (ptr >= 0x10000000 || n > 0x10000000 - ptr)
                return error_result(r, 5);
            r->eax = (uint32_t)SDL_ReadIO(s, dos32_mem(ptr), n);
            bytes += r->eax;
            break;
        }
        case 0x40:
            return error_result(r, 5);
        case 0x42: {
            int32_t offset = (r->ecx << 16) | (uint16_t)r->edx;
            unsigned origin = (uint8_t)r->eax;
            if (origin > 2)
                return error_result(r, 1);
            Sint64 pos = SDL_SeekIO(s, offset, (SDL_IOWhence)origin);
            if (pos < 0)
                return error_result(r, 25);
            r->eax = (uint16_t)pos;
            r->edx = (uint16_t)(pos >> 16);
            break;
        }
        default:
            return 0;
        }
    }
    r->flags &= ~1u;
    return 1;
}

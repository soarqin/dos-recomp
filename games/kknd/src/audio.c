#include "port.h"
#include "host.h"
#undef RECOMP_ENTER
#include "step.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) fprintf(stderr, __VA_ARGS__)
#define memory (dos32_mem(0))
#include "cdrom.h"
static void mix_samples(int *l, int *r);
#define DOS_PCM_MIX mix_samples
#include "sound.h"

void port_out8(CPU *c, uint16_t port, uint8_t value) { sound_write(port, value); }
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) { return sound_read(port); }

static unsigned reads, refills;
SDL_IOStream *disc_file(const char *name) {
    SDL_IOStream *file = cd_open(name);
    if (file)
        ++reads;
    return file;
}

// Eight 240-byte SOS sample descriptors. Streams use alternating buffers
// filled by the game's decoder after the sample completion callback.
enum { DESCRIPTORS = 0x4bfb2c, STRIDE = 240 };
static struct Voice {
    uint32_t data, length, pos, phase, freq, gain, loop, played;
    unsigned bytes, channels;
    bool stream, refill;
} voices[8];

static void buffer(struct Voice *v, uint32_t p) {
    v->data = MEM32(p);
    v->length = MEM32(p + 12);
    v->pos = 0;
    if (v->data >= 0x05000000 || v->length > 0x05000000 - v->data)
        fail("Invalid SOS sample at %x, size %u", v->data, v->length);
}

static int sample(uint32_t p, unsigned bytes) {
    return bytes == 1 ? ((int)MEM8(p) - 128) * 256 : (int16_t)MEM16(p);
}

static void mix_samples(int *l, int *r) {
    for (struct Voice *v = voices; v < voices + SDL_arraysize(voices); ++v) {
        unsigned stride = v->bytes * v->channels;
        if (!v->length || v->refill || v->pos + stride > v->length)
            continue;
        uint32_t a = v->data + v->pos;
        *l += sample(a, v->bytes) * (int)(v->gain & 32767) / 32767;
        *r += sample(a + stride - v->bytes, v->bytes) * (int)(v->gain >> 16) / 32767;
        ++pcm_count;
        v->phase += v->freq;
        while (v->phase >= rate) {
            v->phase -= rate;
            v->pos += stride;
            ++v->played;
            if (v->pos + stride <= v->length)
                continue;
            if (v->stream)
                v->refill = true;
            else if (v->loop < v->length)
                v->pos = v->loop;
            else
                v->length = 0;
            break;
        }
    }
}

void sos(uint32_t pc) {
    uint32_t result = 0;
    struct Voice *v = g_edx < SDL_arraysize(voices) ? voices + g_edx : NULL;
    switch (pc) {
    case 0x462dd9: // Digital system and timer setup
    case 0x462e9c:
    case 0x462f73:
    case 0x463303:
    case 0x4634fa:
        break;
    case 0x4635de: // Initialize driver, return driver handle zero.
        MEM32(g_edx) = 0;
        break;
    case 0x462fad: // Register mixer tick. The host mixes at each retrace.
        MEM32(g_ebx) = 1;
        break;
    case 0x462e35:
    case 0x463a41:
        memset(voices, 0, sizeof voices);
        break;
    case 0x4645bb: {
        uint32_t p = g_edx;
        result = (p - DESCRIPTORS) / STRIDE;
        if (result >= SDL_arraysize(voices) || p != DESCRIPTORS + result * STRIDE)
            fail("Unexpected SOS descriptor %x", p);
        v = voices + result;
        *v = (struct Voice){.gain = MEM32(p + 44), .freq = MEM32(p + 52),
                            .bytes = MEM32(p + 56) / 8, .channels = MEM32(p + 60),
                            .loop = MEM32(p + 48) ? MEM32(p + 16) : UINT32_MAX,
                            .stream = MEM32(p + 92) == 0x4453e6};
        if ((v->bytes != 1 && v->bytes != 2) || (v->channels != 1 && v->channels != 2) ||
            !v->freq || v->freq > 96000)
            fail("Invalid SOS format %u / %u / %u", v->bytes, v->channels, v->freq);
        buffer(v, p);
        break;
    }
    case 0x464517:
        result = !v || !v->length;
        break;
    case 0x46473b:
        if (v)
            *v = (struct Voice){0};
        break;
    case 0x463f8f:
        if (v)
            v->gain = g_ebx;
        break;
    case 0x46408d:
        if (v && v->freq)
            result = (uint64_t)v->played * MEM16(0x4b27c1) / v->freq;
        break;
    default:
        fail("Unknown SOS entry %x from %x", pc, MEM32(g_esp));
    }
    g_eax = result;
}

void timer_poll(void) {
    for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
        struct Voice *v = voices + i;
        if (!v->refill)
            continue;
        v->refill = false;
        uint32_t p = DESCRIPTORS + STRIDE * i;
        dos32_call(0x4453e6, 1, &p);
        ++refills;
        buffer(v, p);
    }
}

void start_audio(bool replay) {
    SDL_IOStream *disc = game_file("CD/kknd.iso", "rb");
    // The volume identifier is at 40 and the root record at 156 in the PVD.
    if (!disc || !cd_mount(disc) || cd_size != 486944768 ||
        memcmp(cd_root - (156 - 40), "KKND ", 5))
        fail("Cannot mount CD/kknd.iso (expected KKND)");
    SDL_CloseIO(disc);
    uint32_t sectors = cd_size / CD_SECTOR;
    dos32_cd_tracks(1, &sectors);
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "KKND opens=%u peak=%u pcm=%u refills=%u\n", reads, peak,
                pcm_count, refills);
    audio_close();
    SDL_free(cd_image);
}

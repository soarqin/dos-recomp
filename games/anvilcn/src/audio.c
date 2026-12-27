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

static unsigned reads;
SDL_IOStream *disc_file(const char *name) {
    SDL_IOStream *file = cd_open(name);
    if (file)
        ++reads;
    return file;
}

static struct Voice {
    uint32_t data, len, pos, phase, gain;
    bool loop, done;
} voices[6];
static unsigned volume = 100;

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
        struct Voice *v = voices + i;
        if (!v->len || v->done)
            continue;
        int sample = ((int)MEM8(v->data + v->pos) - 128) * (int)volume * (int)v->gain / 32767;
        *l += sample;
        *r += sample;
        ++pcm_count;
        v->phase += 11111;
        if (v->phase >= rate) {
            v->phase -= rate;
            if (++v->pos == v->len) {
                v->pos = 0;
                v->done = !v->loop;
            }
        }
    }
}

// HMIMIDIP013195 tracks use low groups first, with bit 7 set on the last byte.
static struct Track {
    uint32_t pos, end, wait;
} tracks[32];
static unsigned track_count, master = 127, level = 127;
static bool playing;

static void stop_song(void) {
    if (playing)
        for (int ch = 0; ch < 16; ++ch) {
            dos_midi_write_data(0xb0 | ch);
            dos_midi_write_data(120);
            dos_midi_write_data(0);
        }
    playing = false;
}

static void delay(struct Track *t) {
    t->wait = 0;
    for (int shift = 0; shift < 28 && t->pos < t->end; shift += 7) {
        uint8_t b = MEM8(t->pos++);
        t->wait |= (b & 127u) << shift;
        if (b & 128)
            return;
    }
    t->pos = t->end;
}

static void load_song(uint32_t p) {
    stop_song();
    if (p > 0x05000000 - 0x388)
        fail("HMP address outside DOS heap");
    uint32_t size = MEM32(p + 32);
    track_count = MEM32(p + 48);
    if (memcmp(dos32_mem(p), "HMIMIDIP013195", 14) || track_count > SDL_arraysize(tracks) ||
        size < 0x388 || size > 0x05000000 - p || MEM32(p + 56) != 120)
        fail("Invalid HMP resource at %x", p);
    uint32_t end = p + size;
    p += 0x388;
    for (unsigned i = 0; i < track_count; ++i) {
        if (end - p < 12 || MEM32(p + 4) < 12 || MEM32(p + 4) > end - p)
            fail("Invalid HMP track");
        tracks[i] = (struct Track){p + 12, p + MEM32(p + 4)};
        delay(tracks + i);
        p = tracks[i].end;
    }
}

static void midi_tick(void) {
    if (!playing)
        return;
    bool active = false;
    for (unsigned i = 0; i < track_count; ++i) {
        struct Track *t = tracks + i;
        while (t->pos < t->end && !t->wait) {
            uint8_t status = MEM8(t->pos++);
            if (status == 0xff && t->end - t->pos == 2 && MEM8(t->pos) == 0x2f) {
                t->pos = t->end;
                break;
            }
            if (status < 0x80 || status >= 0xf0)
                fail("Unexpected HMP status %02x", status);
            unsigned n = (status & 0xe0) == 0xc0 ? 1 : 2;
            if (t->end - t->pos < n)
                fail("Short HMP event");
            dos_midi_write_data(status);
            dos_midi_write_data(MEM8(t->pos++));
            if (n == 2) {
                unsigned v = MEM8(t->pos++);
                if ((status & 0xf0) == 0x90)
                    v = v * level * master / (127 * 127);
                dos_midi_write_data(v);
            }
            delay(t);
        }
        if (t->wait)
            --t->wait;
        active |= t->pos < t->end;
    }
    if (!active)
        stop_song();
}

static unsigned frequency, pending, phase;
// Watcom passes far pointers in two stack slots. Return the callee-pop size.
unsigned sos(uint32_t pc, uint32_t sp) {
    unsigned pop = 0, result = 0;
    if (getenv("ANVIL_LOG"))
        fprintf(stderr, "sos %x %x %x %x %x\n", pc, g_eax, g_ebx, g_ecx, g_edx);
    switch (pc) {
    case 0x42e5c9: // Initialize timer
    case 0x430a3c: // Initialize digital system
    case 0x438ec3: // Initialize MIDI system
    case 0x430ab5:
    case 0x43902f:
    case 0x436a2a: // FM bank (the host uses its own GM bank)
        break;
    case 0x42e6df:
        if (g_ebx == 0x42d368) {
            frequency = g_eax;
            MEM32(MEM32(sp + 4)) = 1;
        } else {
            MEM32(MEM32(sp + 4)) = 2;
        }
        pop = 8;
        break;
    case 0x42ea64:
    case 0x42e6a5:
        frequency = pending = 0;
        break;
    case 0x430af5:
    case 0x43906f:
        MEM32(MEM32(sp + 12)) = 0;
        pop = 16;
        break;
    case 0x42f3a4:
        volume = SDL_min(g_edx, 32767u) * 160 / 32767;
        break;
    case 0x4318f8: {
        unsigned i = (g_ebx - 0x480592) / 124;
        if (i >= SDL_arraysize(voices) || (g_ebx - 0x480592) % 124)
            fail("Invalid sample slot");
        uint32_t start = MEM32(g_ebx), length = MEM32(g_ebx + 8);
        // Sound 0x75 maps to RES.009 entry 401, whose two offsets are
        // equal on this disc. Complete it at the next poll without reading
        // a byte. The guest then releases its lock via the usual callback.
        if (length && (start >= 0x05000000 || length > 0x05000000 - start))
            fail("Invalid PCM buffer at %x, size %u", start, length);
        voices[i] = (struct Voice){.data = start, .len = length, .done = !length,
                                   .gain = SDL_min(MEM32(g_ebx + 20), 32767u),
                                   .loop = MEM32(g_ebx + 12) != 0};
        result = i + 1;
        break;
    }
    case 0x431f11:
        if (g_edx && g_edx <= SDL_arraysize(voices))
            voices[g_edx - 1] = (struct Voice){0};
        break;
    case 0x4313b5:
        memset(voices, 0, sizeof voices);
        break;
    case 0x43981d:
        load_song(MEM32(g_eax));
        MEM32(MEM32(sp + 4)) = 0;
        pop = 8;
        break;
    case 0x43a042:
        playing = true;
        break;
    case 0x4383f7:
        level = SDL_min(g_edx, 127u);
        break;
    case 0x43a509:
        master = SDL_min(g_eax, 127u);
        break;
    case 0x4397b3:
        result = !playing;
        break;
    case 0x438543:
        pop = 8;
        // Fall through to stop on the fade request.
    case 0x43a0d1:
    case 0x439ff8:
    case 0x439594:
        stop_song();
        break;
    default:
        fail("Unknown SOS entry %x from %x", pc, MEM32(sp));
    }
    g_eax = result;
    return pop;
}

void timer_poll(void) {
    // dos32_call pushes the return address. The extra argument supplies CS for RETF.
    uint32_t cs = g_seg_cs;
    while (pending) {
        --pending;
        dos32_call(0x42d368, 1, &cs);
    }
    for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
        if (voices[i].done) {
            voices[i] = (struct Voice){0};
            uint32_t args[] = {cs, 0, 2, i + 1};
            dos32_call(0x42d0d0, 4, args);
        }
    }
}

void start_audio(bool replay) {
    SDL_IOStream *disc = game_file("CD/AOD.iso", "rb");
    // The volume identifier is at 40 and the root record at 156 in the PVD.
    if (!disc || !cd_mount(disc) || cd_size != 530737152 ||
        memcmp(cd_root - (156 - 40), "ANVIL_STD ", 10))
        fail("Cannot mount CD/AOD.iso (expected ANVIL_STD)");
    SDL_CloseIO(disc);
    uint32_t sectors = cd_size / CD_SECTOR;
    dos32_cd_tracks(1, &sectors);
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder, midi_phase;
    phase += frequency;
    pending += phase / 70;
    phase %= 70;
    midi_phase += 120;
    while (midi_phase >= 70) {
        midi_phase -= 70;
        midi_tick();
    }
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "ANVIL_STD opens=%u peak=%u pcm=%u midi=%u\n", reads, peak, pcm_count,
                dos_midi_count());
    audio_close();
    SDL_free(cd_image);
}

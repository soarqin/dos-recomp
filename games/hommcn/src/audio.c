#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <stdlib.h>
#include <limits.h>

static bool headless;
#define LOG(...) fprintf(stderr, __VA_ARGS__)
#define memory (dos32_mem(0))
static void mix_samples(int *l, int *r);
#define DOS_PCM_MIX mix_samples
#include "sound.h"

void port_out8(CPU *c, uint16_t port, uint8_t value) {
    sound_write(port, value);
}
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) {
    return sound_read(port);
}

static struct Timer {
    uint32_t callback;
    unsigned hz, phase;
    bool running;
} timers[8];

// Miles DIG format bits select 16-bit samples and stereo respectively.
// The game fills alternate buffers itself for music and Smacker sound.
static struct Voice {
    struct Buffer {
        const uint8_t *data;
        unsigned size;
    } buffers[2];
    unsigned current, offset, fraction, hz, format, volume, pan, loops;
    bool allocated, playing, stream;
} voices[32];

static int sample(const uint8_t *p, bool wide) {
    return wide ? (int16_t)(p[0] | p[1] << 8) : ((int)p[0] - 128) * 256;
}

static void mix_samples(int *left, int *right) {
    for (unsigned i = 0; i < SDL_arraysize(voices); i++) {
        struct Voice *s = &voices[i];
        if (!s->playing)
            continue;
        struct Buffer *b = &s->buffers[s->current];
        unsigned width = (s->format & 1) ? 2 : 1;
        unsigned stride = (s->format & 2) ? width * 2 : width;
        if (s->offset + stride > b->size) {
            s->playing = false;
            continue;
        }
        const uint8_t *p = b->data + s->offset;
        int l = sample(p, width == 2), r = sample(p + stride - width, width == 2);
        *left += l * (int)s->volume * SDL_min(127, 2 * (127 - (int)s->pan)) / (127 * 254);
        *right += r * (int)s->volume * SDL_min(127, 2 * (int)s->pan) / (127 * 254);
        pcm_count++;
        s->fraction += s->hz;
        s->offset += s->fraction / rate * stride;
        s->fraction %= rate;
        if (s->offset + stride <= b->size)
            continue;
        s->offset = 0;
        if (s->stream) {
            b->size = 0;
            s->current ^= 1;
            s->playing = s->buffers[s->current].size != 0;
        } else if (s->loops == 1)
            s->playing = false;
        else if (s->loops)
            s->loops--;
    }
}

static struct Buffer buffer(unsigned addr, unsigned length) {
    if (addr >= 0x5000000 || length > 0x5000000 - addr)
        return (struct Buffer){0};
    return (struct Buffer){dos32_mem(addr), length};
}

static void reset_voice(struct Voice *s) {
    *s = (struct Voice){.allocated = true, .volume = 127, .pan = 64, .hz = 22050, .loops = 1};
}

// Only handle cdecl calls from HEROES and its video library.
bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t args[5];
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] >= 0x473202)
        return false;
    unsigned h = args[1], v = args[2], rc = 0;
    struct Timer *t = h && h <= SDL_arraysize(timers) ? timers + h - 1 : NULL;
    struct Voice *s = h && h <= SDL_arraysize(voices) ? voices + h - 1 : NULL;
    switch (pc) {
    case 0x473202:
    case 0x473411:
        break;
    case 0x47337e:
        memset(timers, 0, sizeof timers);
        memset(voices, 0, sizeof voices);
        break;
    case 0x473c6b:
        for (unsigned i = 0; i < SDL_arraysize(timers); ++i)
            if (!timers[i].callback) {
                timers[i].callback = h;
                rc = i + 1;
                break;
            }
        break;
    case 0x473ebf:
        if (t)
            t->hz = v;
        break;
    case 0x474089:
        if (t)
            t->running = true;
        break;
    case 0x474227:
        if (t)
            *t = (struct Timer){0};
        break;
    case 0x47462c:
        rc = 1;
        break;
    case 0x474786:
        for (unsigned i = 0; i < SDL_arraysize(voices); ++i)
            if (!voices[i].allocated) {
                reset_voice(&voices[i]);
                rc = i + 1;
                break;
            }
        break;
    case 0x47496a:
        if (s)
            *s = (struct Voice){0};
        break;
    case 0x4749d7:
        if (s)
            reset_voice(s);
        break;
    case 0x474b4a:
        if (s)
            s->buffers[0] = buffer(v, args[3]);
        break;
    case 0x474bcc:
        if (s)
            s->format = v;
        break;
    case 0x474c4e:
        if (s) {
            s->offset = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x474d95:
        if (s)
            s->playing = false;
        break;
    case 0x474e02:
        if (s)
            s->hz = SDL_min(v, 96000u);
        break;
    case 0x474e78:
        if (s)
            s->volume = SDL_min(v, 127u);
        break;
    case 0x474eee:
        if (s)
            s->pan = SDL_min(v, 127u);
        break;
    case 0x474f64:
        if (s)
            s->loops = v;
        break;
    case 0x474fda:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x4750bf:
        rc = s ? s->hz : 0;
        break;
    case 0x4751a4:
        rc = s ? s->volume : 0;
        break;
    case 0x475289:
        rc = s ? s->pan : 0;
        break;
    case 0x47536e:
        rc = s ? s->loops : 0;
        break;
    case 0x4756a7:
        rc = 4096;
        break;
    case 0x4757a0:
        rc = UINT32_MAX;
        if (s && !s->buffers[s->current].size)
            rc = s->current;
        else if (s && !s->buffers[s->current ^ 1].size)
            rc = s->current ^ 1;
        break;
    case 0x475885:
        if (s && v < 2) {
            s->stream = true;
            s->buffers[v] = buffer(args[3], args[4]);
            if (!s->playing && s->buffers[v].size) {
                s->current = v;
                s->offset = 0;
                s->playing = true;
            }
        }
        break;
    case 0x475e23: // Smacker sets user data without registering a callback.
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}

void timer_poll(void) {
    for (unsigned i = 0; i < SDL_arraysize(timers); i++) {
        struct Timer *t = &timers[i];
        while (t->running && t->phase >= 70) {
            t->phase -= 70;
            dos32_call(t->callback, 0, NULL);
        }
    }
}

void start_audio(bool replay) {
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    for (unsigned i = 0; i < SDL_arraysize(timers); ++i)
        if (timers[i].running)
            timers[i].phase += timers[i].hz;
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u\n", peak, pcm_count);
    audio_close();
}

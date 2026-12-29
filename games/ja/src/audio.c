#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) ((void)0)
#define memory (dos32_mem(0))
static void mix_samples(int *l, int *r);
#define DOS_PCM_MIX mix_samples
#include "sound.h"
#include "xmidi.h"

void port_out8(CPU *c, uint16_t p, uint8_t v) { sound_write(p, v); }
void port_out16(CPU *c, uint16_t p, uint16_t v) {
    sound_write(p, v);
    sound_write(p + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t p) { return sound_read(p); }

static struct Timer {
    uint32_t callback, period;
    unsigned phase, pending;
    bool running;
} timers[8];

// Eight effects, a speech channel and the double-buffered stream at 45C21C.
static struct Voice {
    const uint8_t *data[2];
    unsigned size[2], current, pos, fraction, hz, volume, loops;
    bool playing, streaming;
} voices[10];
static unsigned handles, elapsed;

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < handles; ++i) {
        struct Voice *s = &voices[i];
        if (!s->playing)
            continue;
        unsigned n = s->current;
        int v = ((int)s->data[n][s->pos] - 128) * (int)s->volume;
        *l += v;
        *r += v;
        ++pcm_count;
        s->fraction += s->hz;
        while (s->fraction >= rate) {
            s->fraction -= rate;
            if (++s->pos < s->size[n])
                continue;
            s->pos = 0;
            if (s->streaming) {
                s->size[n] = 0;
                n = s->current ^= 1;
                if (s->size[n])
                    continue;
            } else if (!s->loops || --s->loops)
                continue;
            s->playing = false;
            break;
        }
    }
}

static uint32_t word32(const uint8_t *p) {
    uint32_t n;
    memcpy(&n, p, sizeof n);
    return n;
}

static void store32(uint32_t at, uint32_t value) {
    if (at && at <= 0x4000000 - 4)
        memcpy(dos32_mem(at), &value, 4);
}

// The game selects a zero-based sequence in a multi-song XDIR.
static bool select_song(uint32_t at, unsigned index) {
    if (!at || at > 0x4000000 - 30)
        return false;
    const uint8_t *p = dos32_mem(at);
    if (memcmp(p, "FORM", 4) || memcmp(p + 22, "CAT ", 4))
        return false;
    unsigned size = SDL_Swap32BE(word32(p + 26));
    if (size > 0x4000000 - at - 30)
        return false;
    for (unsigned i = 34; i + 8 <= 30 + size;) {
        unsigned len = SDL_Swap32BE(word32(p + i + 4));
        if (len > 30 + size - i - 8)
            break;
        if (!memcmp(p + i, "FORM", 4) && !index--) {
            sequence(p + i, len + 8);
            return music.p != NULL;
        }
        i += 8 + len + (len & 1);
    }
    return false;
}

bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t a[5];
    memcpy(a, dos32_mem(sp), sizeof a);
    if (a[0] < 0x45b000 || a[0] >= 0x467a98)
        return false;
    unsigned h = a[1], value = a[2], rc = 0;
    struct Voice *s = h && h <= handles ? voices + h - 1 : NULL;
    struct Timer *t = h < SDL_arraysize(timers) ? timers + h : NULL;
    switch (pc) {
    case 0x47c602: // startup
    case 0x47c77e: // shutdown
        memset(timers, 0, sizeof timers);
        handles = 0;
        stop_music();
        break;
    case 0x47c811: // hardware preferences
    case 0x47ff47: // GTL path
    case 0x47dfb3: // unsigned mono PCM
        break;
    case 0x47d06b:
        for (; rc < SDL_arraysize(timers) && timers[rc].callback; ++rc) {
        }
        if (rc == SDL_arraysize(timers))
            rc = UINT32_MAX;
        else
            timers[rc] = (struct Timer){.callback = h};
        break;
    case 0x47d249:
        if (t)
            t->period = value;
        break;
    case 0x47d489:
        if (t)
            t->running = true;
        break;
    case 0x47d627:
        if (t)
            *t = (struct Timer){0};
        break;
    case 0x47da19: // install DIG
    case 0x47f3e7: // install MDI
    case 0x47f541: // one sequence handle
        rc = 1;
        break;
    case 0x47db73:
        if (handles < SDL_arraysize(voices))
            rc = ++handles;
        break;
    case 0x47ddbe:
        if (s)
            *s = (struct Voice){.hz = 11025, .volume = 127, .loops = 1};
        break;
    case 0x47df31:
        if (s && value < 0x4000000 && a[3] <= 0x4000000 - value) {
            s->data[0] = dos32_mem(value);
            s->size[0] = a[3];
        }
        break;
    case 0x47e1e9:
        if (s)
            s->hz = SDL_min(value, 96000u);
        break;
    case 0x47e25f:
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x47e34b:
        if (s)
            s->loops = value;
        break;
    case 0x47e035:
        if (s && s->size[0]) {
            s->pos = s->fraction = s->current = 0;
            s->playing = true;
        }
        break;
    case 0x47e17c:
        if (s)
            s->playing = false;
        break;
    case 0x47e3c1:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x47ea38:
        rc = !s ? UINT32_MAX : !s->size[0] ? 0 : !s->size[1] ? 1 : UINT32_MAX;
        break;
    case 0x47eb1d:
        if (s && value < 2 && a[3] < 0x4000000 && a[4] <= 0x4000000 - a[3]) {
            s->streaming = true;
            s->data[value] = dos32_mem(a[3]);
            s->size[value] = a[4];
            if (a[4] && !s->playing) {
                s->current = value;
                s->pos = 0;
                s->playing = true;
            }
        }
        break;
    case 0x47f693:
        rc = select_song(value, a[3]);
        break;
    case 0x47f78c:
        music.playing = music.p != NULL;
        elapsed = 0;
        break;
    case 0x47f8d3:
        stop_music();
        break;
    case 0x47f9c2:
        music.volume = SDL_min(value, 127u) * 100 / 127;
        break;
    case 0x47faba:
        rc = music.playing ? 4 : 2;
        break;
    case 0x480575: // approximate beat and measure for transitions
        store32(value, elapsed / 35 % 4);
        store32(a[3], elapsed / 140);
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}

void timer_poll(void) {
    for (unsigned i = 0; i < SDL_arraysize(timers); ++i) {
        struct Timer *t = timers + i;
        while (t->pending && t->running) {
            --t->pending;
            dos32_call(t->callback, 0, NULL);
        }
    }
}

void start_audio(bool replay) {
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    music.volume = 100;
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    for (unsigned i = 0; i < SDL_arraysize(timers); ++i) {
        struct Timer *t = timers + i;
        if (t->running && t->period) {
            t->phase += 1000000;
            t->pending += t->phase / (70 * t->period);
            t->phase %= 70 * t->period;
        }
    }
    if (music.playing)
        ++elapsed;
    music.clock += 120;
    while (music.clock >= 70) {
        music.clock -= 70;
        sequence_tick();
    }
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u midi=%u\n", peak, pcm_count, dos_midi_count());
    audio_close();
}

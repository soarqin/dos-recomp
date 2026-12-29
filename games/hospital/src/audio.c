#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) ((void)0)
#define memory (dos32_mem(0))
static void mix_samples(int *left, int *right);
#define DOS_PCM_MIX mix_samples
#include "sound.h"
#include "xmidi.h"

void port_out8(CPU *c, uint16_t p, uint8_t v) { sound_write(p, v); }
void port_out16(CPU *c, uint16_t p, uint16_t v) {
    sound_write(p, v);
    sound_write(p + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t p) { return sound_read(p); }

// Bullfrog reads the playback rate directly from the Miles sample structure.
enum { SAMPLE_BASE = 0x600000, STRIDE = 0x100, LIMIT = 0x4000000 };
static struct Voice {
    const uint8_t *data;
    unsigned size, pos, phase, hz, stride, volume, pan, loops;
    uint32_t user[8], eos;
    bool playing, wide, stereo, pending, allocated;
    const uint8_t *queued;
    unsigned queued_size, buffer;
} voices[64];
static unsigned handles, master = 127, midi_master = 127, midi_volume = 127, songs;
static double timer;
static bool paused;

static uint32_t read32(const uint8_t *p) {
    uint32_t value;
    memcpy(&value, p, 4);
    return value;
}
static void store32(uint32_t p, uint32_t value) {
    if (p && p <= LIMIT - 4)
        memcpy(dos32_mem(p), &value, 4);
}

static bool load_wave(struct Voice *s, uint32_t addr) {
    if (!addr || addr > LIMIT - 44)
        return false;
    const uint8_t *p = dos32_mem(addr);
    if (memcmp(p, "RIFF", 4) || memcmp(p + 8, "WAVE", 4))
        return false;
    uint32_t size = read32(p + 4);
    if (size > LIMIT - addr - 8)
        return false;
    size += 8;
    for (unsigned pos = 12; pos + 8 <= size;) {
        const uint8_t *chunk = p + pos;
        unsigned len = read32(chunk + 4);
        if (len > size - pos - 8)
            break;
        if (!memcmp(chunk, "fmt ", 4) && len >= 16) {
            if (read32(chunk + 8) != 0x10001 || (chunk[22] != 8 && chunk[22] != 16))
                return false;
            s->hz = read32(chunk + 12);
            s->wide = chunk[22] == 16;
            s->stride = 1 + s->wide;
        } else if (!memcmp(chunk, "data", 4) && s->stride && len >= s->stride) {
            s->data = chunk + 8;
            s->size = len;
            return true;
        }
        pos += 8 + len + (len & 1);
    }
    return false;
}

static void mix_samples(int *left, int *right) {
    for (unsigned j = 0; j < handles; ++j) {
        struct Voice *s = &voices[j];
        if (!s->playing)
            continue;
        const uint8_t *p = s->data + s->pos;
        int v = s->wide ? (int16_t)(p[0] | p[1] << 8) : (p[0] - 128) * 256;
        const uint8_t *q = s->stereo ? p + s->stride / 2 : p;
        int r = s->wide ? (int16_t)(q[0] | q[1] << 8) : (q[0] - 128) * 256;
        v = v * (int)(master * s->volume) / (127 * 127);
        r = r * (int)(master * s->volume) / (127 * 127);
        *left += v * (127 - (int)s->pan) / 127;
        *right += r * (int)s->pan / 127;
        ++pcm_count;
        s->phase += s->hz;
        while (s->phase >= rate) {
            s->phase -= rate;
            s->pos += s->stride;
            if (s->pos + s->stride <= s->size)
                continue;
            s->pos = 0;
            if (s->queued) {
                s->data = s->queued;
                s->size = s->queued_size;
                s->queued = NULL;
                s->buffer ^= 1;
                continue;
            }
            if (s->loops && !--s->loops) {
                s->playing = false;
                s->pending = s->eos != 0;
                break;
            }
        }
    }
}

static void poll_audio(void) {
    if (timer && dos32_time() >= timer) {
        timer += 0.05;
        uint32_t user = 0;
        dos32_call(0x4aa270, 1, &user);
    }
    for (unsigned j = 0; j < handles; ++j) {
        if (voices[j].pending) {
            voices[j].pending = false;
            uint32_t id = SAMPLE_BASE + STRIDE * j;
            dos32_call(voices[j].eos, 1, &id);
        }
    }
}

bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    if (pc == 0x4bb830 || pc == 0x4bb8d0) { // DPMI lock/unlock on stable guest memory.
        *result = 1;
        return true;
    }
    if (pc == 0x4bbc36) {
        *result = (uint32_t)(dos32_time() * 1000);
        return true;
    }
    if (pc != 0x4cd480 && (pc < 0x4a0590 || pc > 0x4a3f80 || (pc & 15)))
        return false;
    uint32_t args[5], rc = 0;
    memcpy(args, dos32_mem(sp), sizeof args);
    unsigned h = args[1], v = args[2], j = (h - SAMPLE_BASE) / STRIDE;
    struct Voice *s = j < handles ? &voices[j] : NULL;
    switch (pc) {
    case 0x4cd480: // AIL_startup
        rc = 1;
        break;
    case 0x4a0590:
        timer = 0;
        handles = 0;
        memset(voices, 0, sizeof voices);
        stop_music();
        break;
    case 0x4a0700:
    case 0x4a1800:
    case 0x4a3380:
    case 0x4a3f80:
        break;
    case 0x4a0df0:
        if (h != 0x4aa270)
            fail("Unexpected AIL timer %x", h);
        rc = 1;
        break;
    case 0x4a1000:
        if (v != 20)
            fail("Unexpected AIL frequency %u", v);
        break;
    case 0x4a11c0: timer = dos32_time() + 0.05; break;
    case 0x4a1380: timer = 0; break;
    case 0x4a1670:
    case 0x4a31f0:
        store32(h, pc == 0x4a1670 ? 0x610000 : 0x620000);
        break;
    case 0x4a1880:
        for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
            if (!voices[i].allocated) {
                voices[i].allocated = true;
                handles = SDL_max(handles, i + 1);
                rc = SAMPLE_BASE + STRIDE * i;
                break;
            }
        }
        break;
    case 0x4a1a10:
        if (s)
            *s = (struct Voice){0};
        break;
    case 0x4a1a90:
        if (s) {
            uint32_t user[8];
            memcpy(user, s->user, sizeof user);
            *s = (struct Voice){.allocated = true, .volume = 127, .pan = 64, .loops = 1};
            memcpy(s->user, user, sizeof user);
        }
        break;
    case 0x4a1b10:
        rc = s && load_wave(s, v);
        if (rc)
            store32(h + 0x4c, s->hz);
        break;
    case 0x4a1c70:
        if (s) {
            s->wide = v & 1;
            s->stereo = v & 2;
            s->stride = (1 + s->wide) * (1 + s->stereo);
        }
        break;
    case 0x4a1d00:
        if (s && s->data && s->hz && s->hz <= 96000) {
            s->pos = s->phase = 0;
            s->playing = true;
        }
        break;
    case 0x4a1e80: if (s) s->playing = s->pending = false; break;
    case 0x4a1f00: if (s) s->hz = SDL_min(v, 96000u); break;
    case 0x4a1f80: if (s) s->volume = SDL_min(v, 127u); break;
    case 0x4a2000: if (s) s->pan = SDL_min(v, 127u); break;
    case 0x4a2080: if (s) s->loops = v; break;
    case 0x4a2190: rc = s && s->playing ? 4 : 2; break;
    case 0x4a2550: master = SDL_min(v, 127u); break;
    // Smacker alternates two guest buffers and polls for underruns.
    case 0x4a2840: rc = 2048; break;
    case 0x4a2910: rc = !s || s->queued ? UINT32_MAX : s->playing ? s->buffer ^ 1 : 0; break;
    case 0x4a29d0:
        if (!s || !s->stride || args[4] < s->stride || args[3] >= LIMIT ||
            args[4] > LIMIT - args[3] || s->queued)
            fail("Invalid Smacker buffer");
        if (s->playing) {
            s->queued = dos32_mem(args[3]);
            s->queued_size = args[4];
        } else {
            s->data = dos32_mem(args[3]);
            s->size = args[4];
            s->buffer = v;
            s->pos = s->phase = 0;
            s->playing = true;
        }
        break;
    case 0x4a2a60: rc = !s || !s->playing; break;
    case 0x4a2e30:
        if (v && v != 0x4babe0)
            fail("Unexpected sample callback %x", v);
        if (s) s->eos = v;
        break;
    case 0x4a2fd0: if (s && v < 8) s->user[v] = args[3]; break;
    case 0x4a3060: if (s && v < 8) rc = s->user[v]; break;
    case 0x4a3400: rc = 0x630000; break;
    case 0x4a3540:
        if (v && v < LIMIT) {
            sequence(dos32_mem(v), SDL_min(LIMIT - v, 65536u));
            rc = music.p != NULL;
            paused = false;
        }
        break;
    case 0x4a3610:
        music.playing = music.p && music.p < music.end;
        songs += music.playing;
        break;
    case 0x4a3690: paused = music.playing; stop_music(); break;
    case 0x4a3710: music.playing = paused; paused = false; break;
    case 0x4a3790: paused = false; stop_music(); break;
    case 0x4a38a0: midi_volume = SDL_min(v, 127u); break;
    case 0x4a39b0: rc = music.playing ? 4 : paused ? 8 : 2; break;
    case 0x4a3cb0: midi_master = SDL_min(v, 127u); break;
    case 0x4a3ec0: rc = 1; break;
    default: return false;
    }
    *result = rc;
    return true;
}

void start_audio(bool replay) {
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    dos32_on_poll = poll_audio;
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    music.volume = 100 * midi_master * midi_volume / (127 * 127);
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
        fprintf(trace, "audio peak=%u pcm=%u midi=%u songs=%u\n", peak, pcm_count,
                dos_midi_count(), songs);
    audio_close();
}

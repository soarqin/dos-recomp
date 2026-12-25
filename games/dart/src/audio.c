#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) do { if (getenv("DART_LOG")) fprintf(stderr, __VA_ARGS__); } while (0)
static void mix_voice(int *left, int *right);
#define DOS_PCM_MIX mix_voice
#define memory (dos32_mem(0))
#include "sound.h"
#include "xmidi.h"

void port_out8(CPU *c, uint16_t port, uint8_t value) { sound_write(port, value); }
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) { return sound_read(port); }

// TSRVOC uses INT 61h with a zero-based sample in DX. VOC.HED gives
// paragraph offsets, including a sentinel after the fourth voice.
static uint8_t voices[4576], offsets[10];
static unsigned songs, effects, count, position, period, phase;
static uint8_t pcm[4096];

static unsigned offset(unsigned index) {
    return (offsets[index * 2] | offsets[index * 2 + 1] << 8) * 16;
}

void play_voice(unsigned index) {
    if (index >= 4)
        fail("DART0.EXE: unexpected sound %u", index);
    unsigned start = offset(index), end = offset(index + 1);
    if (end > sizeof voices || start + 32 >= end)
        fail("Invalid VOC offsets");
    const uint8_t *v = voices + start;
    unsigned length = v[27] | v[28] << 8 | v[29] << 16;
    if (memcmp(v, "Creative Voice File\x1a", 20) || v[20] != 26 || v[26] != 1 ||
        length < 3 || length > end - start - 30 || length - 2 > sizeof pcm)
        fail("Invalid VOC block");
    period = (256 - v[30]) * rate;
    phase = position = 0;
    count = length - 2;
    if (!v[31]) {
        memcpy(pcm, v + 32, count);
    } else if (v[31] == 2 && (count - 1) * 3 < sizeof pcm) {
        // Creative 2.6-bit ADPCM. A reference byte precedes groups of
        // two three-bit codes and one two-bit code, most significant first.
        int sample = pcm[0] = v[32], scale = 0;
        unsigned bytes = count;
        count = 1;
        for (unsigned i = 1; i < bytes; ++i) {
            unsigned value = v[32 + i] << 1;
            for (int shift = 6; shift >= 0; shift -= 3) {
                int code = (value >> shift) & 7, magnitude = code & 3;
                int step = 1 << scale, delta = magnitude * step + step / 2;
                sample = SDL_clamp(sample + (code & 4 ? -delta : delta), 0, 255);
                pcm[count++] = sample;
                if (magnitude == 3 && scale < 4)
                    ++scale;
                else if (!magnitude && scale)
                    --scale;
            }
        }
    } else {
        fail("Unsupported VOC format %d", v[31]);
    }
    ++effects;
}

static void mix_voice(int *left, int *right) {
    if (position >= count)
        return;
    int sample = ((int)pcm[position] - 128) * 160;
    *left += sample;
    *right += sample;
    ++pcm_count;
    phase += 1000000;
    while (phase >= period) {
        phase -= period;
        ++position;
    }
}

// MIDPAK receives the original XMIDI sequence through INT 66h.
int driver(dos32_regs *r) {
    unsigned op = r->eax & 65535, result = 0;
    if (getenv("DART_LOG") && op != 0x70c && op != 0x70e)
        fprintf(stderr, "drv %x %x %x %x %x %x\n", op, r->ebx, r->ecx, r->edx, r->esi, r->edi);
    switch (op) {
    case 0: // Probe
    case 0x301: // Resident driver installation and shutdown
    case 0x710:
        break;
    case 0x704: {
        unsigned addr = (r->ecx & 65535) * 16 + (r->ebx & 65535);
        // DART leaves SI:DI zero. Read the unpacked size from the last
        // TEST.HED record loaded by 412B59h before this call.
        uint32_t size;
        memcpy(&size, dos32_mem(0x452dfb), sizeof size);
        if (addr >= 0x100000 || size > 0x100000 - addr)
            fail("Invalid XMIDI buffer");
        sequence(dos32_mem(addr), size);
        break;
    }
    case 0x702:
        music.playing = music.p && music.p < music.end;
        songs += music.playing;
        break;
    case 0x705:
        stop_music();
        break;
    case 0x70e:
        result = music.volume;
        break;
    case 0x70f:
        music.volume = SDL_min(r->ebx & 65535, 100u);
        break;
    case 0x70c:
        result = music.playing;
        break;
    default:
        fail("DART0.EXE: unhandled INT 66h AX=%04x", op);
    }
    r->eax = result;
    return 1;
}

void start_audio(bool replay) {
    SDL_IOStream *header = game_file("VOC.HED", "rb");
    SDL_IOStream *data = game_file("VOC.DAT", "rb");
    if (!header || !data || SDL_ReadIO(header, offsets, sizeof offsets) != sizeof offsets ||
        SDL_ReadIO(data, voices, sizeof voices) != sizeof voices)
        fail("Missing or truncated VOC.HED or VOC.DAT");
    SDL_CloseIO(header);
    SDL_CloseIO(data);
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    music.volume = 100;
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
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
        fprintf(trace, "audio peak=%u pcm=%u midi=%u songs=%u effects=%u\n",
                peak, pcm_count, dos_midi_count(), songs, effects);
    audio_close();
}

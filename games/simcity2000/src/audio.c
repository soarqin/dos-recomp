#include "port.h"
#include "step.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>

static bool headless;
#define LOG(...) ((void)0)
static void mix_voice(int *left, int *right);
#define DOS_PCM_MIX mix_voice
#define memory (dos32_mem(0))
#include "sound.h"
#include "xmidi.h"

struct CPU;
void port_out8(struct CPU *c, uint16_t port, uint8_t value) { sound_write(port, value); }
void port_out16(struct CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(struct CPU *c, uint16_t port) { return sound_read(port); }

static unsigned songs, effects, position, count, phase, period;
static const uint8_t *voice;

static void start_voice(const uint8_t *p) {
    count = 0;
    if (memcmp(p, "Creative Voice File\x1a", 20))
        return;
    unsigned off = p[20] | p[21] << 8;
    if (off <= 40000 - 6 && p[off] == 6)
        off += 6; // repeat marker
    if (off > 40000 - 6 || p[off] != 1 || p[off + 5])
        return;
    unsigned length = p[off + 1] | p[off + 2] << 8 | p[off + 3] << 16;
    if (length <= 2 || length > 40000 - off - 4)
        return;
    period = (256 - p[off + 4]) * rate;
    voice = p + off + 6;
    position = phase = 0;
    count = length - 2;
    ++effects;
}

static void mix_voice(int *left, int *right) {
    if (position >= count)
        return;
    int sample = ((int)voice[position] - 128) * 160;
    *left += sample;
    *right += sample;
    ++pcm_count;
    phase += 1000000;
    while (phase >= period) {
        phase -= period;
        ++position;
    }
}

// Preserve the game's file selection, allocations and read paths. Substitute
// the Miles driver calls after SC2000 has populated each guest buffer.
uint32_t audio_service(uint32_t pc) {
    uint32_t result = 1;
    switch (pc) {
    case 0x450aea: // install the two devices without loading DOS DLLs
        MEM32(0x4d3fc8) = 0;
        MEM32(0x4d3fcc) = 1;
        break;
    case 0x450c70: return 0x450de4; // allocated 16 KiB sequence buffer
    case 0x451439: return 0x4514f0; // allocated 40,000-byte DOS sample buffer
    case 0x450f9a:
        g_esp += 4; // discard fclose argument
        sequence(dos32_mem(MEM32(0x4d3fd8)), 0x4000);
        MEM32(0x4ba9e4) = music.p ? 0 : UINT32_MAX;
        return music.p ? 0x4510d6 : 0x4510df;
    case 0x441a64:
        music.playing = music.p && music.p < music.end;
        songs += music.playing;
        break;
    case 0x441a14:
    case 0x441a6e: stop_music(); break;
    case 0x441a82: result = music.playing; break;
    case 0x44199c:
    case 0x441992: break; // set up and register the sample
    case 0x4419b0: start_voice(dos32_mem(MEM32(0x4d3fbc))); break;
    case 0x4419a6: result = position < count ? 2 : 0; break;
    case 0x4419ba: count = 0; break;
    case 0x450c02: stop_music(); count = 0; break;
    default: return pc;
    }
    g_eax = result;
    g_esp += 4;
    return MEM32(g_esp - 4);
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

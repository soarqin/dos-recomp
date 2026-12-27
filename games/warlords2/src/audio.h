#include "xmidi.h"

static unsigned rate, pcm_count;
static const bool mpu_present = false;
static const uint8_t *sample;
static unsigned sample_size, sample_clock, sample_rate;

static void mix_audio(int *left, int *right);
#define DOS_PCM_MIX mix_audio

static bool driver(CPU *c) {
    unsigned addr = seg_off(c->ds, c->si);
    switch (c->ax) {
    case 0x689:
        c->ax = sample_size != 0;
        return true;
    case 0x68a: // DIGPAK preloads unsigned mono samples in guest memory.
        break;
    case 0x68b:
        if (addr > MEM_SIZE - 12)
            return false;
        sample_size = mem_read16(c, c->ds, c->si + 4);
        addr = seg_off(mem_read16(c, c->ds, c->si + 2), mem_read16(c, c->ds, c->si));
        if (sample_size > MEM_SIZE - addr)
            return false;
        sample = memory + addr;
        sample_clock = 0;
        sample_rate = mem_read16(c, c->ds, c->si + 10);
        LOG("sample %u at %u Hz from %x\n", sample_size, sample_rate, addr);
        break;
    case 0x702:
        music.playing = music.p && music.p < music.end;
        break;
    case 0x704: {
        // MIDPAK returns the number of registered sequences. This game
        // tests the result before playing its single EVNT stream.
        addr = seg_off(c->cx, c->bx);
        unsigned size = ((uint32_t)c->di << 16) | c->si;
        if (size > MEM_SIZE - addr)
            return false;
        sequence(memory + addr, size);
        c->ax = music.p != NULL;
        return true;
    }
    case 0x705:
        stop_music();
        break;
    case 0x70c:
        c->ax = music.playing;
        return true;
    case 0x710: // The host MIDI synthesizer supplies the instruments.
        break;
    default:
        return false;
    }
    c->ax = 0;
    return true;
}

static void mix_audio(int *left, int *right) {
    if (music.playing && (music.clock += 120) >= rate) {
        music.clock -= rate;
        sequence_tick();
    }
    if (sample_size) {
        ++pcm_count;
        int value = (*sample - 128) * 160;
        *left += value;
        *right += value;
        if ((sample_clock += sample_rate) >= rate) {
            sample_clock -= rate;
            ++sample;
            --sample_size;
        }
    }
}

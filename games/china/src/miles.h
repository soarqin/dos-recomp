// CHINA reads the WAV header and keeps the raw PCM buffers in guest memory.
// The mixer gets their format, size and speed separately at 405EE3h-405F26h.
static struct Sample {
    const uint8_t *data;
    unsigned length, position, fraction, hz, stride, volume;
    bool stereo, wide, playing;
} voices[16];
static unsigned handles, sequences, master = 127;

static int sample(const uint8_t *p, bool wide) {
    return wide ? (int16_t)(p[0] | p[1] << 8) : ((int)p[0] - 128) * 256;
}

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < handles; ++i) {
        struct Sample *s = voices + i;
        if (!s->playing)
            continue;
        const uint8_t *p = s->data + s->position;
        int left = sample(p, s->wide);
        int right = s->stereo ? sample(p + s->stride / 2, s->wide) : left;
        *l += left * (int)s->volume / 200 * (int)master / 127;
        *r += right * (int)s->volume / 200 * (int)master / 127;
        ++pcm_count;
        s->fraction += s->hz;
        while (s->fraction >= rate) {
            s->fraction -= rate;
            s->position += s->stride;
            if (s->position > s->length - s->stride) {
                s->playing = false;
                break;
            }
        }
    }
}

static const uint8_t *song;
static bool loop, paused;

static uint32_t word32(const uint8_t *p) {
    uint32_t n;
    memcpy(&n, p, sizeof n);
    return n;
}

// Only intercept calls from the cdecl wrappers in CHINA. The game allocates
// eight sequence handles but only plays the first one (48DDAC).
bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t args[4];
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] < 0x405840 || args[0] > 0x406010)
        return false;
    unsigned handle = args[1], value = args[2];
    struct Sample *s = handle && handle <= handles ? &voices[handle - 1] : NULL;
    uint32_t rc = 0;
    switch (pc) {
    case 0x435033: // startup
        handles = sequences = 0;
        music.volume = 100;
        break;
    case 0x4351d8:
        handles = sequences = 0;
        loop = false;
        song = NULL;
        stop_music();
        break;
    case 0x4389da: // timbre library path
    case 0x435269: // hardware preferences
        break;
    case 0x436285: // install DIG
    case 0x437c1c: // install MDI
        rc = 1;
        memcpy(dos32_mem(handle), &rc, sizeof rc);
        rc = 0;
        break;
    case 0x4364a8:
        if (handles < SDL_arraysize(voices))
            rc = ++handles;
        break;
    case 0x436c55:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x436738: // set_sample_file on headerless PCM, followed by init_sample
        break;
    case 0x4366d3:
        if (s)
            *s = (struct Sample){.volume = 127};
        break;
    case 0x436898:
        if (s && value <= 3) {
            s->wide = value & 1;
            s->stereo = value & 2;
            s->stride = (s->wide + 1) * (s->stereo + 1);
        }
        break;
    case 0x436823:
        if (s && value && value < 0x4000000 && args[3] <= 0x4000000 - value) {
            s->data = dos32_mem(value);
            s->length = args[3];
        }
        break;
    case 0x436aa1:
        if (s)
            s->hz = SDL_min(value, 96000u);
        break;
    case 0x436b0e:
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x43709c:
        master = SDL_min(value, 127u);
        break;
    case 0x43690d:
        if (s && s->data && s->hz && s->stride && s->length >= s->stride) {
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x436a3c:
    case 0x43666e:
        if (s)
            s->playing = false;
        break;
    case 0x437e3f:
        if (sequences < 8)
            rc = ++sequences;
        break;
    case 0x437f7f: {
        if (!value || value > 0x4000000 - 30)
            break;
        const uint8_t *p = dos32_mem(value);
        if (memcmp(p, "FORM", 4) || memcmp(p + 22, "CAT ", 4))
            break;
        unsigned size = SDL_Swap32BE(word32(p + 26));
        if (size > 0x4000000 - value - 30)
            break;
        sequence(p, 30 + size);
        song = music.p;
        rc = song != NULL;
        break;
    }
    case 0x43806a:
    case 0x438134:
        paused = false;
        music.playing = song != NULL;
        break;
    case 0x4380cf:
        paused = true;
        stop_music();
        break;
    case 0x437f1a:
    case 0x438199:
        loop = false;
        song = NULL;
        stop_music();
        break;
    case 0x4386c1:
        music.volume = SDL_min(value, 127u) * 100 / 127;
        break;
    case 0x4382e8:
        loop = !value;
        break;
    case 0x438355:
        rc = handle == 1 && music.playing ? 4 : 2;
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}

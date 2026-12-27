// The game submits raw PCM from the AGG archive via the Miles 3.6B API.
// Keep the guest buffers alive only until AIL_end_sample or the last loop.
static struct Sample {
    const uint8_t *data;
    unsigned length, position, fraction, hz, stride, volume, loops;
    bool stereo, wide, playing, allocated;
    const uint8_t *queued;
    unsigned queued_size, buffer;
} voices[16];
static unsigned handles;

static int sample(const uint8_t *p, bool wide) {
    return wide ? (int16_t)(p[0] | p[1] << 8) : ((int)p[0] - 128) * 256;
}

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < handles; ++i) {
        struct Sample *s = voices + i;
        if (!s->playing || !s->data)
            continue;
        const uint8_t *p = s->data + s->position;
        int left = sample(p, s->wide);
        int right = s->stereo ? sample(p + s->stride / 2, s->wide) : left;
        *l += left * (int)s->volume / 200;
        *r += right * (int)s->volume / 200;
        ++pcm_count;
        s->fraction += s->hz;
        while (s->fraction >= rate) {
            s->fraction -= rate;
            s->position += s->stride;
            if (s->position > s->length - s->stride) {
                if (s->queued) {
                    s->data = s->queued;
                    s->length = s->queued_size;
                    s->queued = NULL;
                    s->buffer ^= 1;
                    s->position = 0;
                    continue;
                }
                if (s->loops == 1) {
                    s->playing = false;
                    break;
                }
                if (s->loops)
                    --s->loops;
                s->position = 0;
            }
        }
    }
}

static struct Timer {
    uint32_t callback;
    unsigned hz;
    double next;
} timers[2];

static void timers_poll(void) {
    for (unsigned i = 0; i < SDL_arraysize(timers); i++) {
        struct Timer *t = timers + i;
        if (t->next && dos32_time() >= t->next) {
            t->next += 1.0 / t->hz;
            uint32_t user = 0;
            dos32_call(t->callback, 1, &user);
        }
    }
}

static void put32(uint32_t addr, uint32_t value) {
    if (addr)
        memcpy(dos32_mem(addr), &value, sizeof value);
}

bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t args[5], rc = 0;
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] < 0x480000 || args[0] >= 0x496f00)
        return false;
    unsigned h = args[1], v = args[2];
    struct Sample *s = h && h <= handles ? &voices[h - 1] : NULL;
    switch (pc) {
    case 0x4a8c80: // Startup
        rc = 1;
        break;
    case 0x4a0060: // Driver preferences
    case 0x49b2fa: // GTL filename
        break;
    case 0x4a0270:
        memset(timers, 0, sizeof timers);
        handles = 0;
        break;
    case 0x49f6c0: // Register the two sound and game clock callbacks.
        if (h != 0x48ad6f && h != 0x48ada2)
            fail("Unexpected timer callback %x", h);
        rc = h == 0x48ada2;
        timers[rc].callback = h;
        break;
    case 0x49f430:
        if (h < 2)
            timers[h].hz = v;
        break;
    case 0x49f1e0:
        if (h < 2 && timers[h].hz)
            timers[h].next = dos32_time() + 1.0 / timers[h].hz;
        break;
    case 0x49c540: // No external MIDI driver in CD audio mode.
        put32(h, 0);
        break;
    case 0x49eb40:
        put32(h, 1);
        break;
    case 0x49e880:
        for (unsigned i = 0; i < SDL_arraysize(voices); i++)
            if (!voices[i].allocated) {
                voices[i].allocated = true;
                rc = i + 1;
                handles = SDL_max(handles, rc);
                break;
            }
        break;
    case 0x49e600:
        if (s)
            *s = (struct Sample){.allocated = true, .volume = 127, .hz = 11025, .loops = 1, .stride = 1};
        break;
    case 0x49e340:
        if (s) {
            s->wide = v & 1;
            s->stereo = v & 2;
            s->stride = (1 + s->wide) * (1 + s->stereo);
        }
        break;
    case 0x49dfc0:
        if (s)
            s->hz = SDL_min(v, 96000u);
        break;
    case 0x49dd80:
        if (s)
            s->loops = v;
        break;
    case 0x49e410:
        if (s && v && v < 0x4000000 && args[3] <= 0x4000000 - v) {
            s->data = dos32_mem(v);
            s->length = args[3];
        }
        break;
    case 0x49df00:
        if (s)
            s->volume = SDL_min(v, 127u);
        break;
    case 0x49d9b0:
        rc = s ? s->volume : 0;
        break;
    case 0x49dbb0:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x49e290:
        if (s && s->data && s->stride && s->length >= s->stride) {
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x49e080:
    case 0x49e6b0:
        if (s) {
            s->playing = false;
            s->queued = NULL;
            if (pc == 0x49e6b0)
                s->allocated = false;
        }
        break;
    // Smacker fills two alternating buffers using the same PCM driver.
    case 0x49d250:
        rc = 2048;
        break;
    case 0x49c850:
    case 0x49c9f1:
    case 0x49de40:
        break;
    case 0x49cf20:
        rc = s && !s->playing;
        break;
    case 0x49d150:
        rc = !s || s->queued ? UINT32_MAX : s->playing ? s->buffer ^ 1 : 0;
        break;
    case 0x49d060:
        if (!s || !s->stride || args[4] < s->stride || args[3] >= 0x4000000 ||
            args[4] > 0x4000000 - args[3])
            fail("Invalid Smacker PCM buffer");
        if (s->playing) {
            s->queued = dos32_mem(args[3]);
            s->queued_size = args[4];
        } else {
            s->data = dos32_mem(args[3]);
            s->length = args[4];
            s->buffer = v;
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x4998b0: // Red Book device, all times in milliseconds.
        rc = cd_last ? 1 : 0;
        break;
    case 0x4994a0:
        rc = cd_last;
        break;
    case 0x4993b0:
        if (v && v <= cd_last) {
            put32(args[3], cd_tracks[v].start * 1000 / 75);
            put32(args[4], cd_tracks[v].end * 1000 / 75);
        }
        break;
    case 0x4995a0:
        rc = cd_audio.decoder ? 1 : 3;
        break;
    case 0x4991b0:
        rc = (uint64_t)cd_audio.position * 1000 / CD_RATE;
        break;
    case 0x498e90:
    case 0x499800:
        cd_stop();
        rc = 3;
        break;
    case 0x498f90: {
        unsigned start = (v * 75 + 500) / 1000, end = (args[3] * 75 + 500) / 1000;
        for (unsigned i = 2; i <= cd_last; i++)
            if (start >= cd_tracks[i].start && start < cd_tracks[i].end && start < end) {
                play(i, start - cd_tracks[i].start, end - start);
                break;
            }
        rc = cd_audio.decoder ? 1 : 3;
        break;
    }
    default:
        return false;
    }
    *result = rc;
    return true;
}

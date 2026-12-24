// FS5 uses one MODE2/2352 BIN with a two-second pregap before track 2.
// MIMIC reads installed assets. Only CD-DA requests need the mounted disc.
#define DOS_CD_AUDIO
enum { TRACKS = 21, SECTOR = 2352, GAP = 150, SAMPLES = 588 };
static struct {
    SDL_IOStream *file;
    unsigned start[TRACKS + 2], sector, end, sample, fraction;
    int16_t pcm[SAMPLES][2];
} disc;

static void cd_mount_cue(SDL_IOStream *cue, const char *path) {
    size_t size;
    char *sheet = SDL_LoadFile_IO(cue, &size, false);
    if (!sheet || !size || memchr(sheet, 0, size))
        fail("Cannot read %s", path);
    char *context;
    unsigned track = 0, indexed = 0;
    bool file = false, gap = false;
    for (char *line = SDL_strtok_r(sheet, "\r\n", &context); line;
         line = SDL_strtok_r(NULL, "\r\n", &context)) {
        while (SDL_isspace(*line))
            ++line;
        unsigned n, m, s, f;
        char mode[16];
        if (!file && !SDL_strcasecmp(line, "FILE \"FS5.BIN\" BINARY")) {
            file = true;
            continue;
        }
        if (file && sscanf(line, "TRACK %u %15s", &n, mode) == 2 && n == track + 1 &&
            track == indexed && n <= TRACKS && !strcmp(mode, n == 1 ? "MODE2/2352" : "AUDIO")) {
            track = n;
            continue;
        }
        if (track == 2 && indexed == 1 && !gap && !strcmp(line, "PREGAP 00:02:00")) {
            gap = true;
            continue;
        }
        if (sscanf(line, "INDEX 01 %u:%u:%u", &m, &s, &f) == 3 && track == indexed + 1 &&
            m < 100 && s < 60 && f < 75) {
            unsigned at = (m * 60 + s) * 75 + f + (track == 1 ? 0 : GAP);
            if (track == 1 ? at != 0 : at <= disc.start[track - 1] + (track == 2 ? GAP : 0))
                fail("Bad track %u in %s", track, path);
            disc.start[++indexed] = at;
            continue;
        }
        fail("Unsupported CUE line in %s: %.60s", path, line);
    }
    SDL_free(sheet);
    disc.file = game_file("img/FS5.bin", "rb");
    if (!gap || indexed != TRACKS || !disc.file || SDL_GetIOSize(disc.file) != 405884640)
        fail("Check img/FS5.cue and img/FS5.bin for the 21-track FS5 CD");
    disc.start[TRACKS + 1] = SDL_GetIOSize(disc.file) / SECTOR + GAP;
    if (disc.start[TRACKS] >= disc.start[TRACKS + 1])
        fail("Track outside FS5.bin");
}

static void cd_stop(void) {
    disc.end = 0;
    if (disc.file)
        SDL_CloseIO(disc.file);
    disc.file = NULL;
}

static void cd_mix(unsigned rate, int *left, int *right) {
    if (disc.sector >= disc.end)
        return;
    if (disc.sample == SAMPLES) {
        if (SDL_ReadIO(disc.file, disc.pcm, SECTOR) != SECTOR)
            fail("Truncated CD sector %u", disc.sector);
        disc.sample = 0;
    }
    *left += disc.pcm[disc.sample][0];
    *right += disc.pcm[disc.sample][1];
    disc.fraction += 44100;
    while (disc.fraction >= rate) {
        disc.fraction -= rate;
        if (++disc.sample == SAMPLES)
            ++disc.sector;
    }
}

static unsigned msf(unsigned sector) {
    sector += 150; // Absolute MSF includes the lead-in.
    return (sector / 4500 << 16) | (sector / 75 % 60 << 8) | (sector % 75);
}

static bool disc_service(CPU *c) {
    uint16_t s = c->es, p = c->bx;
    if (c->ax == 0x1500) {
        c->bx = 1;
        c->cx = 3;
        return true;
    }
    if (c->ax == 0x1501) {
        mem_write8(c, s, p, 0);
        mem_write32(c, s, p + 1, 0xf0000100);
        return true;
    }
    if (c->ax != 0x1510 || c->cx != 3)
        return false;
    unsigned op = mem_read8(c, s, p + 2);
    if (op == 3) {
        uint16_t seg = mem_read16(c, s, p + 16), off = mem_read16(c, s, p + 14);
        unsigned code = mem_read8(c, seg, off);
        if (code == 6)
            mem_write32(c, seg, off + 1, 0x210); // Closed drive, audio and Red Book addressing
        else if (code == 9)
            mem_write8(c, seg, off + 1, 1);
        else if (code == 10) {
            mem_write8(c, seg, off + 1, 1);
            mem_write8(c, seg, off + 2, TRACKS);
            mem_write32(c, seg, off + 3, msf(disc.start[TRACKS + 1]));
        } else if (code == 11) {
            unsigned track = mem_read8(c, seg, off + 1);
            if (!track || track > TRACKS)
                fail("Invalid CD track %u", track);
            mem_write32(c, seg, off + 2, msf(disc.start[track]));
            mem_write8(c, seg, off + 6, track == 1 ? 0x40 : 0);
        } else if (code == 1)
            mem_write32(c, seg, off + 2, mem_read8(c, seg, off + 1) ? msf(disc.sector) : disc.sector);
        else if (code != 12) // Q-channel polling checks only the request's busy bit.
            fail("Unsupported CD query %u", code);
    } else if (op == 0x84) {
        unsigned start = mem_read32(c, s, p + 14), length = mem_read32(c, s, p + 18);
        unsigned limit = disc.start[TRACKS + 1];
        if (start < disc.start[2] || start >= limit || length > limit - start ||
            SDL_SeekIO(disc.file, (start - GAP) * SECTOR, SDL_IO_SEEK_SET) < 0)
            fail("Invalid CD play %u + %u", start, length);
        disc.sector = start;
        disc.end = start + length;
        disc.sample = SAMPLES;
        disc.fraction = 0;
        LOG("CD play %u length %u\n", start, length);
    } else if (op == 0x85)
        disc.end = 0;
    else
        return false;
    mem_write16(c, s, p + 3, disc.sector < disc.end ? 0x300 : 0x100);
    return true;
}

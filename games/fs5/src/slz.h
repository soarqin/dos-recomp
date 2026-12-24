// MIMIC functions 0502h and 0202h operate on expanded files. The SLZ1
// header carries the destination length, followed by LSB-first LZSS flags.
static Sint64 read_asset(SDL_IOStream *f, const char *name, unsigned addr, bool load_data) {
    uint8_t header[8];
    Sint64 size = SDL_GetIOSize(f);
    if (size < 0)
        return -1;
    if (size < 8 || SDL_ReadIO(f, header, 8) != 8 || memcmp(header, "SLZ1", 4)) {
        if (load_data && (size > MEM_SIZE - addr || SDL_SeekIO(f, 0, SDL_IO_SEEK_SET) < 0 ||
                          SDL_ReadIO(f, memory + addr, size) != size))
            fail("Cannot read %s", name);
        return size;
    }
    unsigned length = header[4] | header[5] << 8 | header[6] << 16 | (unsigned)header[7] << 24;
    if (length > MEM_SIZE || size > MEM_SIZE)
        fail("Invalid SLZ1 size in %s", name);
    if (!load_data)
        return length;
    if (length > MEM_SIZE - addr)
        fail("Invalid destination for %s", name);
    size_t count;
    uint8_t *data = SDL_LoadFile_IO(f, &count, false);
    if (!data || count != size - 8)
        fail("Truncated SLZ1 stream in %s", name);
    uint8_t window[4096] = {0};
    unsigned pos = 0xfee, written = 0, i = 0;
    while (written < length) {
        if (i >= count)
            fail("Missing SLZ1 flags in %s", name);
        unsigned flags = data[i++];
        for (int bit = 0; bit < 8 && written < length; ++bit, flags >>= 1) {
            if (i + ((flags & 1) ? 1 : 2) > count)
                fail("Truncated SLZ1 token in %s", name);
            unsigned src = data[i++], n = 1;
            if (!(flags & 1)) {
                src |= (data[i] & 0xf0) << 4;
                n = (data[i++] & 15) + 3;
            }
            if (n > length - written)
                fail("Oversized SLZ1 token in %s", name);
            for (unsigned j = 0; j < n; ++j) {
                uint8_t value = (flags & 1) ? src : window[(src + j) & 4095];
                window[pos++ & 4095] = value;
                memory[addr + written++] = value;
            }
        }
    }
    SDL_free(data);
    return length;
}

// The supplied music banks have OPNA and SSGx timbres, while FMOPL2
// only accepts OPL2. Keep the sequencer, timing and notes in the DOS
// drivers. Reduce each four-operator patch to a modulator and a carrier.
static void opl_bank(CPU *c) {
    uint16_t src = c->si;
    if (mem_read32(c, c->fs, src) != 0x414e504f) // OPNA
        return;
    unsigned length = mem_read16(c, c->fs, src + 4);
    if (length < 256 || mem_read8(c, c->fs, src + 6) != 128)
        fail("Invalid OPNA timbre table");

    // Four private banks above conventional RAM, below the math stub
    // and EMS frame. The driver restores FS, SI and CX on return.
    unsigned slot = mem_read8(c, c->ss, c->bp + 0x24);
    if (slot >= 4)
        fail("Unexpected timbre slot %u", slot);
    uint16_t dest = 0xc800 + 0x120 * slot;
    uint8_t *bank = memory + dest * 16;
    memset(bank, 0, 8 + 256 + 128 * 32);
    memcpy(bank, "OPL2", 4);
    mem_write16(c, dest, 4, 256 + 128 * 32);
    bank[6] = 128;
    bank[7] = 32;
    for (unsigned i = 0; i < 128; i++) {
        unsigned index = mem_read16(c, c->fs, src + 8 + 2 * i);
        unsigned offset = 256 + i * 32;
        mem_write16(c, dest, 8 + 2 * i, offset);
        uint8_t *out = bank + 8 + offset;
        out[16] = out[22] = out[28] = 0xff; // No external LFO.
        if (index == 0xffff) {
            // A simple sustained voice for the separate SSG channels.
            out[1] = out[2] = 0x21;
            out[3] = 0x25;
            out[4] = 0x12;
            out[5] = out[6] = 0xf2;
            out[7] = out[8] = 0x28;
            continue;
        }
        if (index < 256 || index + 26 > length)
            fail("Invalid OPNA instrument %u", i);
        uint16_t at = src + 8 + index;
        uint8_t algorithm = mem_read8(c, c->fs, at);
        out[0] = ((algorithm >> 2) & 14) | ((algorithm & 7) == 7);
        for (unsigned op = 0; op < 2; op++) {
            uint16_t p = at + (op ? 3 : 1);
            out[1 + op] = 0x20 | (mem_read8(c, c->fs, p + 2) & 15);
            unsigned level = (mem_read8(c, c->fs, p + 6) & 127) >> 1;
            out[3 + op] = SDL_min(63, level + (op || (out[0] & 1) ? 8 : 0));
            out[5 + op] = ((mem_read8(c, c->fs, p + 10) & 30) << 3) |
                          ((mem_read8(c, c->fs, p + 14) & 31) >> 1);
            out[7 + op] = mem_read8(c, c->fs, p + 22);
        }
    }
    c->fs = dest;
    c->si = 0;
    c->cx = 1;
}

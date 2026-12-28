"""Use the aligned Graph filter and the no-coprocessor Turbo Pascal probe."""

from common.tests.paths import (
    BP, BX, DI, DS, DX, ES, IP, REGS, SP, SS, Runner as PathRunner, put,
)

COUNTS = dict(enumerate((1169, 1969, 24759, 2980, 2115, 489)))
MUTABLE = {(5, 0x9000, 0x10): (1, 5)}
MATH = {3: (0xC65, 0x3283, 0x2F53)}


def images(port, game):
    for module, base, data, _, _ in port.images(game):
        yield module, base, *port.prepare(module, base, data)


class Runner(PathRunner):
    def reference(self, key, block):
        m, cs, ip = key
        if m != 3 or cs != 0xC65 or ip not in (0x871, 0x877):
            return super().reference(key, block)
        # Without an 8087, ESC does not write the control word. Run the OUT
        # and the original clearing MOV in Unicorn, ignoring only the ESC.
        assert block.raw[-2:] == (b"\xdb\xe3" if ip == 0x871 else b"\xd9\x3f")
        self.pushed = []
        at = cs * 16 + ip
        self.uc.ctl_remove_cache(at, at + len(block.raw))
        self.uc.emu_start(at, at + len(block.raw) - 2, count=len(block.ops) - 1)
        assert self.uc.reg_read(REGS[IP]) == ip + len(block.raw) - 2
        self.uc.reg_write(REGS[IP], ip + len(block.raw))
        return True


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    # Full-screen buffers must not overlap code or the interrupt table.
    if m == 1 and cs == 0xB6B:
        put(ram, state[DS], 0xFA1, 0, 0x4000, 0, 0x5000)
    if m == 4 and cs == 0xB65:
        for off in (8, 20):
            put(ram, state[SS], state[BP] - off, 0, 0x4000)

    if m in (0, 1, 4) and cs == (0x800 if m else 0x200) and ip == 0x232:
        put(ram, state[ES], state[BX] + 2, 0x2CE if m else 0x291, cs)
    if key == (0, 0x3B4, 0x105F):
        state[BX] = 0x11AD
    if key == (4, 0x800, 0x3115):
        state[BX] = 0x3130

    # PKWARE output callback and the window after flushing 4 KiB.
    if key in ((1, 0xD2C, 0xE66), (4, 0xDC8, 0xE70)):
        callback = (0x338, 0xB6B) if m == 1 else (0x35D, 0xB65)
        put(ram, state[ES], 0x616, *callback)
    if (m == 1 and cs == 0xD2C) or (m == 4 and cs == 0xDC8):
        put(ram, state[DS], 0x36E if m == 1 else 0x2AC2, state[ES])
        if ip in (0xE7C, 0xE86):
            put(ram, state[SS], state[SP], 0, 0x600)
        put(ram, state[ES], 0x604, 0x1100)
    if key == (2, 0x2763, 0x96B):
        put(ram, state[SS], state[BP] - 10, 90)
    if key in ((2, 0x56C6, 0x7D1), (3, 0x8C4, 0x7E6)):
        put(ram, state[SS], state[BP] - 0x104, 0)
        put(ram, state[DS], 0x4B6, 0xA3 if m == 2 else 0xA5, cs)
    if key == (2, 0x56C6, 0x17D9):
        put(ram, state[SS], state[SP], state[SS], 0x6000)
        put(ram, state[SS], 0x6000, 0, 0x13E8, cs)
    if key in ((2, 0x5877, 0x22E), (3, 0xA6D, 0x201)):
        put(ram, cs, 0x74, 0x200, state[DS])
        put(ram, state[DS], 0x202, 639, 349, 639, 349, 10000, 10000)
    if key in ((2, 0x5A77, 0x12D), (3, 0xC65, 0x11C)):
        state[ES], state[BX] = (0x56C6 if m == 2 else 0x8C4), 0x55
    if key == (3, 0xC65, 0xDF8):
        put(ram, state[SS], state[SP] + 2, 0x500, state[ES])
        put(ram, state[ES], 0x514, 0xCFD, cs)
    if key == (3, 0xC65, 0x1BFE):
        put(ram, state[SS], state[BP] - 2, 0x100)
    if m == 3 and cs == 0xC65 and ip in (0x1F86, 0x1FF1):
        put(ram, state[DS], state[DI] + 6, 0x8000)
    if key == (3, 0xC65, 0x2AD5):
        state[DX] = 0x4000
    # The two trigonometric helpers pop the near return address into DI.
    if cs in (0x5877, 0xA6D):
        shift = 0x80 if m == 2 else 0
        if ip in (0xA0D + shift, 0xA1A + shift):
            state[DI] = (0x944 if ip == 0xA0D + shift else 0x94B) + shift
    if key == (5, 0x9000, 0x10):
        # The actual filter belongs to a different dispatch module. Use
        # EGAVGA's own far status callback for this isolated call/return.
        put(ram, cs, 0x11, 0x98, cs)

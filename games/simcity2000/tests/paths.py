"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "simcity2000"
    base = BASE
    idtr = IDTR
    fpu_control = 0x127F  # Watcom 53-bit precision
    write_limit = 100000
    masked_ops = ("mul",)
    rotate_counts = (", 0x10", ", 4")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        if variant:
            s[:6] = [1] * 6 if variant in (1, 7, 8) else [16, 8, 1, 16, 8, 16]
        if variant in (1, 7, 8):
            s[6] = 1
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if variant in (2, 3, 7, 8):
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(
                    struct.pack("<I", (i % 19 + 1) if variant in (2, 7) else 1)
                    for i in range(512)
                )
                self.seed(at, data)
        if 4 <= variant <= 6:
            s[:6] = [16, 16, 16, 0, 8, 16]
            pattern = (b"\1\0\0\0", b"\1", b"\0\1\0\0")[variant - 4]
            for at, n in (
                (0, 0x6000),
                (0x2FC00, 0x800),
                (0x37C00, 0x800),
                (0x4D2000, 0x5000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        # Watcom far procedures return to the flat code selector after
        # removing their locals and restoring the saved registers.
        sp = s[7]
        # Tile and building lookups subtract their first valid type ID.
        # Use actual writable arrays with room for negative displacements.
        if any("0x4d279" in i.op_str for i in block):
            words(0x4D2798, 0x60000, 0x62000)
        if a in (0x441190, 0x4411BA):
            words(0x4BA196, 16, sp)
        if a in (0x45F186, 0x45F219):
            self.seed(s[6] - 12, struct.pack("<ff", 2.0, 2.0))
            self.seed(s[6] + 12, struct.pack("<d", 1.0))
        if a == 0x45E082:
            words(0x4D615A, 2, 1)
            s[3] = 4
        if a == 0x46B648:
            self.seed(s[6] - 0x24, struct.pack("<d", 2.0))
        if a == 0x46367B:
            words(0x4C743A, BASE, 8)
        if a == 0x469135:
            s[5] = 0
        if a == 0x46CF01:
            words(sp, 0x35000, 16)
        if a == 0x46FB1B:
            words(0x4E093C, 16)
        if a == 0x476590:
            words(sp + 4, 0x24000, 0x26000)
            words(0x24000, 0x80008, 0x10000)
        if a == 0x479D46:
            words(0x4E258C, 0x24000, 0x25000)
        if 0x47A700 <= a < 0x47AA00:
            words(0x4E0420, 0x10001, 0x10001)
        if a == 0x48DC58:
            words(s[6] + 0xA4, 0x24000)
            words(s[6] + 0x78, 0x25000)
            words(0x25000, 0x26000)
        if 0x490B30 <= a <= 0x490D93:
            s[6] = 16  # raster width in words for REP STOSW
        if a in (0x4411CF, 0x465BF3):
            words(s[6] if a == 0x4411CF else sp, 0, 0, 16, 16, *([0] * 8), BASE, 8, 0x202)
        if a in (0x4411D9, 0x46A782):
            words(s[6], 0, 0, 16, 16)
            words(0x4B9CAA if a == 0x4411D9 else sp + 4, BASE, 8)
        if a == 0x45E8E2:
            words(sp, BASE, 8)
        if a == 0x46368D:
            words(0x4C7434, 0x35000, 16)
            words(0x35000, *([0] * 7), 16, 16, BASE, 8, 0x202)
        if a == 0x465C8A:
            words(s[6], 0, BASE, 8, 0x202)
        if a == 0x465C96:
            words(sp, BASE, 8, 0x202)
        if a == 0x467644:
            words(sp, 16, 16, *([0] * 11), BASE, 8, 0x202)
        if a == 0x46C89B:
            words(sp + 32, 16, 16, BASE, 8)
        if a == 0x46CBE3:
            words(sp, 16, 16, *([0] * 8), BASE, 8, 0x202)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SC2000.EXE", 9)

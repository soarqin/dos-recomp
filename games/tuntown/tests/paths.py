"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "tuntown"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    masked_ops = ("mul", "aam", "rol", "shld", "shrd")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        if a == 0x400499:
            s[0] = 2  # short back-reference distance
        if a in (0x4027DF, 0x4042B6, 0x4117AA, 0x41AD35):
            self.seed(0x445B4E, struct.pack("<HI", 16, sp))
        if a in (0x40442C, 0x4044DE):
            # The two DOMO scans leave ESI just beyond the marker.
            words(0x445B8F, 0x600000)
            words(0x4480AE, 64)
            words(0x441EFD if a == 0x40442C else 0x441F21, 0x800000)
            s[4] = 0x780000 + (16 if a == 0x40442C else 8)
            self.seed(0x780000, bytes(range(64)))
        if a == 0x4056E6:
            words(0x441ED9, 0x610000)
        if a == 0x405764:
            words(0x441EE5, 0x620000)
            words(0x4480AE, 1024)
        if a in (0x4138D4, 0x4138F8):
            words(0x445B8B, 100)
        if a == 0x423ECE:
            words(0x448C7D, 15, 20, 3)
        if a == 0x4254B8:
            s[6] = 1  # record number, stride 800
        # Keyboard, mouse and Miles handlers restore their own frames.
        if a == 0x41AD4F:
            words(sp, 0, 0, 0, 0, 16, *irq)
        if a == 0x41C83B:
            self.seed(sp, struct.pack("<H11I", 0x202, 0, 0, 0, 16, 16, 0, 0, 0, 0, BASE, 8))
        if a == 0x425DA4:
            words(0x45DFA6, 16)
        if a in (0x425E5F, 0x425E99):
            words(0x45E9B4, 16, sp)
            words(0x45DF8C, BASE, 8)
            words(s[6], 0, 0, 16, 16, *([0] * 8), *irq)
        if a == 0x425EB5:
            words(sp, *irq)
        if variant:
            s[:6] = [16, 8, 1, 16, 8, 16]
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if 2 <= variant < 4:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(
                    struct.pack("<I", (i % 19 + 1) if variant == 2 else 1)
                    for i in range(512)
                )
                self.seed(at, data)
        if variant >= 4:
            s[:6] = [16, 16, 16, 0, 8, 16]
            pattern = (b"\1\0\0\0", b"\1", b"\0\1\0\0")[variant - 4]
            for at, n in (
                (0, 0x6000),
                (0x2FC00, 0x800),
                (0x37C00, 0x800),
                (0x450000, 0x12000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "TUNTOWN.EXE", 7)

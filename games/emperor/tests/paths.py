"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "emperor"
    base = BASE
    idtr = IDTR
    selectors = (0x60, 0xa000)
    masked_ops = ("aam", "rol")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        # Constructor returns a pointer to the embedded base class.
        if a in (0x40C2C4, 0x40C36E, 0x40C524, 0x40D441, 0x40F190,
                 0x40FE68, 0x410277, 0x41EC75):
            s[0] = 0x16000
        if a in (0x40F692, 0x40F854):
            words(s[6] + 0x14, 0x16000)
            words(0x1606B, 100)
        if a in (0x402AB4, 0x45EF16, 0x45EF68, 0x45EFBA, 0x476B76, 0x476CEB,
                 0x476EE1, 0x477080, 0x4771F1, 0x480205):
            words(0x4B9810, 0x16000)
            words(0x1600E, 5)
            words(0x1602E, 5)
        # Non-zero float divisors and a positive logarithm argument.
        if a in (0x47AA79, 0x47AAEB):
            self.seed(s[6] - 12, struct.pack("<f", 2.0))
        if a == 0x493DAD:
            self.seed(s[6] - 0x24, struct.pack("<d", 1.0))
        if a == 0x41274A:
            words(0x4BD2B0, BASE, 8)
        if a == 0x412751:
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a in (0x48FD51, 0x48FDC0):
            words(sp, 16, 16, *([0] * (8 if a == 0x48FD51 else 11)), *irq)
        if 0x490900 <= a < 0x491400 and block[0].mnemonic == "jmp":
            s[1] = 1
        if a == 0x4918B1:
            s[5] = 0
        if a == 0x493804:
            words(0x2A, 16)
            words(0x1C, 0x39000)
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
                (0x4A0000, 0x50000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SKING.EXE", 7)

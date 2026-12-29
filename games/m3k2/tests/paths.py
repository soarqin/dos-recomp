"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze, executable


class Compare(Probe):
    module = "m3k2"
    base = BASE
    idtr = IDTR
    write_limit = 8192
    masked_ops = ("mul",)

    def __init__(self, library, image, optimized):
        super().__init__(library, image)
        self.optimized = optimized

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        if self.optimized:
            # Optimized Watcom code uses EBP for small indices and divisors.
            if variant in (1, 7, 8):
                s[6] = 1
            if a == 0x43E8B1:
                s[2] = 0
                words(0x468DC8, 3000)
            if a in (0x445AFA, 0x445B40, 0x44679C, 0x4467E3):
                words(s[7] + 0x434, 100, 100)
            # Flat selectors, callbacks and saved registers on DOS/4GW stacks.
            sp = s[7]
            irq = [BASE, 8, 0x202]
            if a == 0x4564F4:
                words(0x45604A, 16, 0x4524BA)
            if a == 0x45652A:
                words(0x456052, sp, 16)
                words(sp + 32, 0, 0, 16)
            if a in (0x45654D, 0x456556):
                words(sp, 16, 4, *irq)
                words(0x456044, BASE, 8)
            if a in (0x451CB9, 0x451DD7):
                words(0x463380, BASE, 8)
            if a in (0x451CC0, 0x451DDE):
                words(s[6], 0, 0, 16, 16, *([0] * 8), *irq)
            if a == 0x4536FA:
                words(s[6], 0, 16, BASE, 8)
            if a == 0x45B7F2:
                words(sp, 0, 0x14000)
                words(0x1402A, 16)
                words(0x1401C, sp)
            if a == 0x45BA0D:
                s[1] = 3
            # The blitters keep scanline counts in EBP.
            if a in (0x44E5D2, 0x44EFE6, 0x44FDA7, 0x4513F6, 0x451570):
                s[6] = 16
                s[1] = 0x18000
                words(0x480300, 0xA0000)
        else:
            # Nonzero denominators for city and army ratios.
            if a == 0x40AE5E:
                words(0x48693C, 2000)
            if a in (0x447DBC, 0x447E06, 0x447FB7):
                words(0x478DA4, 5000, 3000)
            # Flat selectors, callbacks and saved registers on DOS/4GW stacks.
            sp = s[7]
            irq = [BASE, 8, 0x202]
            if a == 0x458F50:
                words(0x458AA6, 16, 0x459D75)
            if a == 0x458F86:
                words(0x458AAE, sp, 16)
                words(sp + 32, 0, 0, 16)
            if a in (0x458FA9, 0x458FB2):
                words(sp, 16, 4, *irq)
                words(0x458AA0, BASE, 8)
            if a in (0x45C2FA, 0x45C418):
                words(0x4733EC, BASE, 8)
            if a in (0x45C301, 0x45C41F):
                words(s[6], 0, 0, 16, 16, *([0] * 8), *irq)
            if a == 0x45D492:
                words(s[6], 0, 16, BASE, 8)
            if a == 0x46669A:
                words(sp, 0, 0x14000)
                words(0x1402A, 16)
                words(0x1401C, sp)
            if a == 0x4668B5:
                s[1] = 3
            # The blitters keep scanline counts in EBP.
            if a in (0x45DE52, 0x45E866, 0x45F627, 0x460C76, 0x460DF0):
                s[6] = 16
                s[1] = 0x18000
                words(0x494638, 0xA0000)
        if variant:
            s[:6] = [1] * 6 if self.optimized and variant in (1, 7, 8) else [16, 8, 1, 16, 8, 16]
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
                (0x474000, 0x22000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    name = executable(game)
    runner = Compare(Compare.library(exe), image, name == "M3K2.EXE")
    return runner.check(report, blocks, name, 9 if runner.optimized else 7)

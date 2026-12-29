"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "super2"
    base = BASE
    idtr = IDTR
    write_limit = 4096
    repeat_limit = 2048

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        # Original callers supply nonzero skill coefficients and unit IDs.
        if a in (0x4124AA, 0x41EF3E, 0x41EFA5, 0x44292E, 0x4473F7):
            words(0x4CBF44, 0x19000)
            self.seed(0x19000, bytes([2]) * 128)
            words(s[6] - 0x24, 1)
            words(0x10, 1)
        if a == 0x431C16:
            words(0x18, 0xFFFFFFFF)
        if a == 0x471D6B:
            s[1] = 0x100
        if a in (0x47D75B, 0x487EED, 0x48F2A4, 0x494B2E):
            s[0] = s[1] = 1
        # SI contains the number of pixels until the next video bank.
        if a in (0x4911AA, 0x492457, 0x49479A):
            s[4] = 16
        if a == 0x48B251:
            words(s[6] - 16, 0x12000, 0x13000, 0x14000, 0x15000)
        if a == 0x4A555B:
            words(0x4BE5A0, 0x14000)
        # DPMI callbacks switch stacks and restore real segment selectors.
        irq = [BASE, 8, 0x202]
        saved = [0, 0, 16, 16] + [0] * 8
        sp = s[7]
        if a in (0x437938, 0x43BF97, 0x4895C8):
            if a == 0x4895C8:
                s[1], s[2] = sp, 16
            words(s[6] if a == 0x43BF97 else sp, *saved, *irq)
        if a == 0x471B34:
            s[0], s[3] = BASE, 8
            words(s[6], *saved)
        if a == 0x474CF9:
            words(sp, 0, s[6], 16)
            words(s[6] + 16, 0x14000, 0x15000)
        if 0x474F7C <= a <= 0x475395:
            words(0x4B8130, 16)
            for stack in (0x4B63E4, 0x4B77F4, 0x4B7BFC, 0x4B8004, 0x4B67EC):
                words(stack, 0x39000, 16)
            for dest in (0x4B8150, 0x4B8158, 0x4B8160):
                words(dest, BASE, 8)
            words(sp, 0x202)
            if a in (0x474FCB, 0x475015, 0x4750B5):
                words(sp if a == 0x4750B5 else 0x39000, *([0] * 8), 16, 16, *irq)
            if a == 0x475151:
                words(sp, 16, 16, *irq)
            if a in (0x475196, 0x47520C, 0x475280, 0x475288):
                words(sp + (40 if a == 0x475280 else 0), 0, 16, 16, *irq)
            if a == 0x475383:
                words(0x39000, *saved[1:], *irq)
        if a == 0x49DE8A:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a == 0x4A4ACB:
            words(0x4BD368, sp, 0x100010)
            words(sp, 16, 16, s[6])
        if a == 0x4A5106:
            self.seed(0x4BE59A, struct.pack("<HI", 16, sp))
        if a == 0x4A5122:
            words(sp + 28, 16, 16, *([0] * 7), *irq)
        if a == 0x4A5388:
            words(sp, 16, 16, *([0] * 10), *irq)
        if a in (0x4A5390, 0x4A5398):
            words(0x4BF625, BASE, 8)
        if a == 0x4A5F09:
            words(sp, 16, BASE)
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
                (0x4C0000, 0x20000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SUPER2.EXE", 7)

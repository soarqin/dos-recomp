"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "china"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    fpu_control = 0x127F  # Watcom 53-bit precision
    write_limit = 100000
    masked_ops = ("mul",)
    rotate_counts = (", 0x10",)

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
                (0x480000, 0x12000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        # Restore the mouse driver and timer interrupt stack frames. The
        # timer saves a 16-bit FLAGS word below the 32-bit IRET frame.
        sp = s[7]
        if a == 0x40870A:
            words(sp, 0, 0, 16, BASE, 8)
        if a == 0x4310BC:
            words(sp, 16, 16, 0, 0x202)
            words(0x4312AA, BASE, 8)
        if a == 0x4311F9:
            words(sp, 16)
            words(sp + 38, BASE, 8, 0x202)
        if a in (0x4555AB, 0x4555E5):
            words(0x48A423, 16, sp)
            words(0x4899F8, BASE, 8)
            words(s[6], 0, 0, 16, 16)
            words(s[6] + 48, BASE, 8, 0x202)
        if a == 0x455601:
            words(sp, BASE, 8, 0x202)
        # Two active countries with nonzero counts. The default empty
        # records would set the x87 divide exception in the saved AX.
        if a == 0x4185C0:
            s[5] = 1
            words(0x48B148, 0x18000, 0)
            words(0x18020, 2)
            words(0x18020 + 252, 1)
        if a == 0x418605:
            s[1], s[2] = 0x18000, 0x18000 + 252
            words(s[1] + 30, 2)
            words(s[2] + 30, 1)
        if a == 0x431C66:
            words(s[6] - 0x524, (64 << 16) | 64)  # VESA window size and granularity
        if a in (0x448CBF, 0x448EAD):
            s[0] = 0x18000
        if a == 0x44AB11:
            s[3] = 0x18000
        if a == 0x4554F0:
            words(0x489A12, 16)
        if a == 0x46B2C5:
            s[5] = 0  # EDI:ESI divided by ECX
        if a == 0x473180:
            words(sp, 1, 0x18000)
            words(0x18018, BASE, sp)
            words(0x1802A, 16)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "CHINA.EXE", 9)

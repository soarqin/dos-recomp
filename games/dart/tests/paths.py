"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "dart"
    base = BASE
    idtr = IDTR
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
                (0x420000, 0x40000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        # Watcom far procedures return to the flat code selector after
        # removing their locals and restoring the saved registers.
        sp = s[7]
        last = block[-1]
        # The graphics routines clear all 640 * 480 pixels in one REP.
        if a in (0x40D30C, 0x40F7D8, 0x410E99, 0x411598):
            words(0x452165, 0x1000000)
        if a == 0x41A771:
            s[5] = 0  # high half of EDI:ESI must be smaller than ECX
        if a == 0x417010:
            self.seed(sp, struct.pack("<dd", 2.0, 1.0))
        if a == 0x41C886:
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))
        if last.mnemonic == "retf":
            # Each of these epilogues starts by restoring ESP from EBP.
            sp = s[6] + 4 * sum(i.mnemonic == "pop" for i in block)
            words(sp - 4, 16, BASE, 8)
        if a == 0x4128F0:
            words(sp, 16, 0, 0, BASE, 8, 0x202)
        if a == 0x412A94:
            words(sp, 16, 16)
            words(0x4528DE, BASE, 8)
        if a == 0x418C80:
            words(sp, 16, 16)
            words(sp + 52, BASE, 8, 0x202)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "DART0.EXE", 9)

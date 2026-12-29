"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "aps"
    base = BASE
    idtr = IDTR
    write_limit = 32768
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
                (0x45B000, 0x90000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        # VBE mode record, centred map tile and intro animation buffer.
        if a == 0x40B6D4:
            words(s[6] - 4, 0x14000)
            words(0x14004, 64)
        if a == 0x41A483:
            words(s[6] - 16, 512, 0)
            words(0x485BB0, 0x14000)
        if a == 0x443675:
            words(0x4569C2, 0x14000)
        if a == 0x4493A6:
            # Watcom longjmp restores SS:ESP from the saved context.
            words(s[7], 0, 0x14000)
            words(0x1402A, 16)
            words(0x1401C, s[7])
        # Saved DS, return address and CS for the INT 33h callback.
        sp = s[7]
        if a == 0x42BBFB:
            words(s[6], 0, 0, 0, 16, BASE, 8)
        # Timer prologue, stack switch, chain to previous IRQ and IRETD.
        for start, data, resume, chain, done in (
            (0x4419A8, 0x4414F8, 0x4419DE, 0x441A01, 0x441A0A),
            (0x4440CC, 0x443C1C, 0x44410C, 0x444139, 0x444142),
        ):
            if a == start:
                words(data + 6, 16, 0x4427AB)
            if a == resume:
                words(data + 14, sp, 16)
                words(sp + 32, 0, 0, 16)
            if a in (chain, done):
                words(sp, 16, 4, BASE, 8, 0x202)
                words(data, BASE, 8)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "APS0.EXE", 9)

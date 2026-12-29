"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "kknd"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    masked_ops = ("mul", "aam", "rol", "shld", "shrd")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        if a == 0x48D516:
            # EXEC restores the caller's saved stack and segment registers.
            words(0x4BA97C, sp, 0x00100010)
            words(sp, 16, 16, s[6])
        if a == 0x48E16B:
            # The formatter handles zero separately before taking log10.
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))
        # Flat protected-mode frames and chained far vectors.
        if block[-1].mnemonic == "retf":
            words(sp, BASE, 8)
        for addr, slot in ((0x405561, 0x4AA280), (0x40566A, 0x4AA280),
                           (0x4198EA, 0x4AC922), (0x47DE2D, 0x4B73A4),
                           (0x4843CC, 0x4B98AD), (0x4843D4, 0x4B98AD)):
            if a == addr:
                words(slot, BASE, 8)
        if a in (0x405626, 0x44FC58, 0x45C0AF):
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a in (0x4056A7, 0x4899B0):
            words(sp, 16, 0, 0, 0, *irq)
        if a in (0x405808, 0x40584B, 0x444AC1):
            words(sp, *irq)
            words(0x4B1FA0, 16)
            words(0x4B27AE, 0x20000)
        if a == 0x4666DF:
            words(sp, 16, 16, *([0] * 8), *irq)
        if a == 0x4843C4:
            words(sp, 16, 16, *([0] * 10), *irq)
        if a == 0x4198FC:
            words(0x4AC91C, sp, 16)
            words(sp, *([0] * 7), 16, 16, *irq)
        if a == 0x47DDD7:
            words(0x4B73C4, 0x36000, 16)
        if a == 0x47DE04:
            words(0x4B73BC, sp, 16)
        if a in (0x47DE2D, 0x47DE41):
            self.seed(sp, struct.pack("<IIIHIII", 0, 0, 16, 0x202, *irq))
        # Thread start and stack switch records.
        if a == 0x4055D5:
            words(0x4AB2E1, 0x27000)
            words(0x2700C, sp, 16)
        if a == 0x4058E0:
            s[0], s[3] = 0x36000, 0x28000
            words(0x4AB2BA, sp, 16)
        if a == 0x405A6B:
            words(s[0] + 12, sp, 16)
        if a == 0x4832D1:
            words(sp, 0, s[6], 16, 0, 0, 16, 16)
            words(s[6] + 16, 0x20000, 0x21000)
        if a == 0x4850DA:
            words(sp + 4, 0x28000)
            words(0x2801C, sp, 16)
            words(0x2802A, 16)
        if a == 0x40CA29:
            s[2] = 512
        if a == 0x40D66D:
            s[0] = 0x20000
        if a == 0x485AFF:
            s[3] = 0x20000
        if a in (0x47E3E8, 0x47E466, 0x47E4F9):
            s[:4] = [64, 128, 256, 512]
            words(sp + 0x28, 1024)
        if a in (0x4175AB, 0x4272E2, 0x42A401, 0x42ACF1, 0x43A494,
                 0x4446C9, 0x459F44, 0x48290D):
            s[0] = s[1] = s[4] = 0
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
                (0x4A0000, 0x36000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "KKND.EXE", 7)

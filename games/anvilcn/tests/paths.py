"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "anvilcn"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    masked_ops = ("mul", "aam", "rol", "shld", "shrd")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        if a == 0x402FDC:
            self.seed(0x453909, struct.pack("<HI", 16, sp))
        if a == 0x402FEF:
            self.seed(sp, struct.pack("<12IHII", 0, 0, 16, 16, *([0] * 8), 0x202, BASE, 8))
        if a == 0x416705:
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a in (0x416820, 0x42D145, 0x42D368):
            words(sp, BASE, 8)
        if a == 0x43B714:
            words(0x47004A, BASE, 8)
        if a == 0x43B726:
            words(0x470044, sp, 16)
            words(sp, *([0] * 7), 16, 16, *irq)
        if a == 0x43EF50:
            words(sp, 16, 16, *([0] * 11), *irq)
        if a in (0x40729D, 0x411764, 0x419C4E):
            s[0] = 1
        if 0x43FA91 <= a <= 0x4404D5 and block[-1].op_str.startswith("dword ptr cs:"):
            s[1] = 1
        if a == 0x41A460:
            words(0x47EE10, s[6] + 32)
            words(sp + 4, 0x600000)
        for site, field in ((0x40CFCB, 0x475FE9), (0x40D15C, 0x475F99),
                            (0x40D18A, 0x475F95), (0x415708, 0x47D2C0), (0x42832F, 0x47F6B4)):
            if a == site:
                words(field, 8192)
        if a == 0x44231F:
            # The decimal formatter handles zero separately before FYL2X.
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))
        if a == 0x440A41:
            s[5] = 1
        if a == 0x442ED9:
            s[3] = 1024
        if 0x442EAD <= a < 0x443B00:
            # Watcom screen functions read the BIOS data area and font pointers.
            words(0x4701DF, 16)
            words(0x4701E7, 16)
            words(0x480D6C, 0x00080008)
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
    return runner.check(report, blocks, "ANVIL.EXE", 7)

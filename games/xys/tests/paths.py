"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "xys"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    masked_ops = ("mul", "aam", "bt", "rol", "shld", "shrd")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        # Use in-range table indices, nonzero divisors and finite HP ratios.
        if block[-1].mnemonic == "jmp" and "*4" in block[-1].op_str:
            s[:6] = [0] * 6
        if a in (0x41ECAD, 0x423E9F, 0x4284BC):
            s[0] = s[1] = 0
            words(0x4861D2, 100)
            words(0x4861F8, 30)
        if a == 0x43E15B:
            s[5] = s[6]
        if a == 0x455430:
            s[2] = 0x50000
            words(s[2] + 0x14, 1, 20)
            words(s[2] + 0x40, 5, 8)
        if a in (0x4592B5, 0x45990B):
            words(0x741E54, 120)
        if a == 0x4606AD:
            s[5] = 0
        # Mouse, timer, keyboard and real-mode callbacks save different frames.
        if a == 0x40C4BF:
            words(0x6D43A4, sp, 16)
        if a == 0x40C4CF:
            words(sp, 0, 0, 16, BASE, 8)
        if a == 0x43243C:
            words(sp + 0x54, BASE, 8)
        if a in (0x434C20, 0x43E9E2):
            words(sp + 8, 0, 0, 16, 16, *([0] * 8), *irq)
        if a == 0x446656:
            words(0x475BA6, BASE, 8)
        if a == 0x446668:
            words(0x475BA0, sp, 16)
            words(sp, *([0] * 7), 16, 16, *irq)
        if a == 0x44673E:
            words(sp + 4, BASE, 8)
            words(s[6], 0, 0, 16, 16)
        if a in (0x44F9C2, 0x44FABE):
            words(0x475D9C, BASE, 8)
        if a in (0x44FBA1, 0x44FBE1):
            words(0x4767D0, 16, sp)
            words(s[6], 0, 0, 16, *([0] * 8), 16, *irq)
            words(0x475DA2, BASE, 8)
        if a == 0x44FBFD:
            words(sp, 16, *irq)
        if a == 0x451D2D:
            words(sp, 0, s[6], 16, 0, 0, 16, 16)
            words(s[6] + 16, 0x50000, 0x51000)
        if a == 0x45EBBC:
            words(sp, 16, 16, *([0] * 11), *irq)
        if a == 0x464EAB:
            words(0x476F04, sp, 0x100010)
            words(sp, 16, 16)
        if a == 0x465364:
            s[4], s[1] = 16, sp
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if variant:
            s[:6] = [16, 8, 1, 16, 8, 16]
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if variant == 2:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(struct.pack("<I", i % 19 + 1) for i in range(512))
                self.seed(at, data)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "MAP.EXE", 3)

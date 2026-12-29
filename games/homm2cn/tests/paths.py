"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "homm2cn"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    masked_ops = ("mul", "aam", "bt", "rol", "shld", "shrd")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        if block[-1].mnemonic == "jmp" and "*4" in block[-1].op_str:
            s[:6] = [0] * 6
        # Real stack layouts for IRQ returns, DPMI switches and far calls.
        if a in (0x4028BC, 0x4A696E, 0x4BF36B):
            if a == 0x4BF36B:
                s[1], s[2] = sp, 16
            words(s[6] if a == 0x4A696E else sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a == 0x4A674E:
            words(sp, 0, 0, 16, BASE, 8)
        if a == 0x4AC8B2:
            words(0x4F89E8, BASE, 8)
        if a == 0x4BF98E:
            words(sp, 0, 0x20000)
            words(0x2002A, 16)
            words(0x2001C, sp)
        if a == 0x4C035C:
            words(s[6], 0, 0, 16, 16, *([0] * 6), BASE, 8)
            s[0], s[3] = BASE, 8
        # Valid creature counts, player indices and hit points.
        if a in (0x40EDFF, 0x40EE4B, 0x40EFD4, 0x417709, 0x427DAA, 0x4403A1,
                 0x440426, 0x441E07, 0x459D60):
            s[6] = 1
            s[5] = 2
        if a == 0x417FFF:
            s[2] = 0
        if a in (0x41E66D, 0x4420BE, 0x4518F6):
            s[0] = 0x10000
        if a == 0x408B96:
            words(s[0] + 0xB4F, 2 << 24)
        if a == 0x410CA2:
            words(s[4] + 0x48B, 2 << 24)
        if a == 0x415C37:
            words(0x4FE2B6, 2 << 24)
        if a in (0x425858, 0x4264C1, 0x46943B, 0x46953A):
            words(s[4] + 0xC2, 10)
        if a in (0x427777, 0x42789D):
            words(s[5] + 0x22A, 0x0202)
        if a == 0x434A24:
            words(s[6] - 0x4E, 1)
        if a in (0x43CE54, 0x43D057, 0x467480):
            s[1] = s[3] = 0x10000
        if a == 0x4439F4:
            words(0x4FDF00, 0x20000)
            words(0x20001, 3)
        if a == 0x4634B9:
            words(0x4FE978, 0x100000)
        if a in (0x464FDA, 0x468DAA):
            words(s[5] + 0x354F + s[0] * 1154 + 0xC2, 10)
        if a == 0x466822:
            words(s[4] + 0x21F, 2 << 24)
        if a in (0x4687A9, 0x46887D):
            words(s[1] + 0x3547, 2)
        if a == 0x46C14E:
            words(0x48B, 2 << 24)
        if a == 0x47192A:
            words(0x5005C0, 3)
        if a == 0x475029:
            words(0x4FF942, 120)
        # Supply finite ratios for x87 divisions.
        if a == 0x44073B:
            words(sp + 0x110, 1, 1)
        if a == 0x4685AF:
            words(sp + 0x14, 2)
            words(sp + 0x24, 1)
        if a == 0x4BBB2A:
            self.seed(sp, struct.pack("<dd", 1.0, 2.0))
        # Library tables, sample rates and bounded video spans.
        if a == 0x48C700:
            words(s[3] + 8, 2)
            words(0x503358, 16, 8)
        if a in (0x48D624, 0x48D8BF):
            words(0x5058AC, 0x100000)
        if a == 0x48DA3D:
            words(0x5058A8, 0x20000, 0x21000, 0x22000)
            words(0x22000, 1)
        if a == 0x492C98:
            s[0] = 0x4000
        if a in (0x494C4A, 0x494D21):
            s[1] = s[5] + 16
        if a == 0x4A31DE:
            words(s[4] + 0x48, 2 << 16)
        if a in (0x4A370E, 0x4A37DB, 0x4A3912, 0x4A3977):
            words(s[5] + 0x78, 2 << 16)
            words(s[5] + 0xAC, 2 << 16)
        if a == 0x4A40F5:
            words(s[6] + 0x34, 4 << 16)
        if a == 0x4AD760:
            words(s[2] + 0x40, 2, 4)
            words(s[2] + 0x18, 8)
        if a == 0x4B1605:
            words(0x506288, 120)
        if a == 0x4B9451:
            s[5] = 0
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
    return runner.check(report, blocks, "HEROES2.EXE", 3)

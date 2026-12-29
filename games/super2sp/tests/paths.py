"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "super2sp"
    base = BASE
    idtr = IDTR
    masked_ops = ("aam", "rol")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        saved = [0, 0, 16, 16] + [0] * 8
        # Screen copies use 76,800 dwords and non-overlapping frame buffers.
        if a in (0x40EA6D, 0x40EA99, 0x44C14C, 0x44C16A):
            words(s[6] - 0x14, 0x600000, 0x700000, 0x800000)
            s[0] = 0x700000
        if a in (0x414AF7, 0x414B90, 0x414BF7, 0x414D45):
            words(0x4FF5E4, 0x19000)
            self.seed(0x190D6, bytes([2]) * 10)
            words(0x4FF660, 0x1A000)
        if a == 0x437E54:
            words(0x18, 0xFFFFFFFF)
        if a == 0x454F9B:
            words(0x4FF660, 0x19000, 0x1A000)
        if a == 0x4801E3:
            s[1] = 0x101
        # Valid indices into the compiler's CS-relative dispatch tables.
        if a in (0x49731B, 0x4A0A6D, 0x4A4205, 0x4B64C4, 0x4BBD4E) or (
            0x4AE9C5 <= a <= 0x4AF409 and block[0].mnemonic == "jmp"
        ):
            s[0] = s[1] = 1
        if a == 0x4AF975:
            s[5] = 1
        # SI is the part of the span drawn before the bank switch.
        if a in (0x4B7A7C, 0x4B7C77, 0x4B83BC):
            s[4] = 1
        if a == 0x4B2471:
            words(s[6] - 16, 0x12000, 0x13000, 0x14000, 0x15000)
            self.seed(s[6] - 80, bytes([1, 0, 0, 0, 128]))
        if a == 0x4D0D4A:
            self.seed(sp, struct.pack("<dd", 2, 4))
        # DPMI saved selectors, stack switches and 32-bit interrupt frames.
        if a == 0x48EB81:
            words(sp, 0, s[6], 16)
            words(s[6] + 16, 0x14000, 0x15000)
        if 0x48EE04 <= a <= 0x48F220:
            words(0x4EAD38, 16)
            for stack in (0x4E9014, 0x4EA424, 0x4EA82C, 0x4EAC34, 0x4E941C):
                words(stack, 0x39000, 16)
            for dest in (0x4EAD58, 0x4EAD60, 0x4EAD68):
                words(dest, BASE, 8)
            words(sp, 0x202)
            if a in (0x48EE53, 0x48EE9D, 0x48EF3D):
                words(sp if a == 0x48EF3D else 0x39000, *([0] * 8), 16, 16, *irq)
            if a == 0x48EFD9:
                words(sp, 16, 16, *irq)
            if a in (0x48F01E, 0x48F094, 0x48F108, 0x48F110):
                words(sp + (40 if a == 0x48F108 else 0), 0, 16, 16, *irq)
            if a == 0x48F20B:
                words(0x39000, *saved[1:], *irq)
        if a in (0x4A139E, 0x4A149A):
            words(0x4EF448, BASE, 8)
        if a in (0x4A157D, 0x4A15BD):
            words(0x4EFE7C, 16, sp)
            words(0x4EF44E, BASE, 8)
            words(s[6], 0, 0, 16, *([0] * 8), 16, *irq)
        if a == 0x4A15D9:
            words(sp, 16, *irq)
        if a == 0x4AD2ED:
            s[1], s[2] = sp, 16
            words(sp, *saved, *irq)
        if a in (0x4ADE15, 0x4ADE84, 0x4CF654):
            extra = {0x4ADE15: 0, 0x4ADE84: 3, 0x4CF654: 2}[a]
            words(sp, 16, 16, *([0] * (8 + extra)), *irq)
        if a == 0x4C750E:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a == 0x4C7766:
            s[0], s[3] = BASE, 8
            words(s[6], *saved)
        if a == 0x4CE7EB:
            words(0x4F0CCC, sp, 0x100010)
            words(sp, 16, 16, s[6])
        if a == 0x4CEE26:
            self.seed(0x4F1EF6, struct.pack("<HI", 16, sp))
        if a == 0x4CEE42:
            words(sp + 28, 16, 16, *([0] * 7), *irq)
        if a in (0x4CF65C, 0x4CF664):
            words(0x4F2F81, BASE, 8)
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
                (0x4E0000, 0x40000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SUPERSP.EXE", 7)

"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "hommcn"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    fpu_control = 0x127F  # Watcom 53-bit precision
    write_limit = 100000
    masked_ops = ("mul",)
    rotate_counts = (", 0x10",)

    def compare_block(self, out, index, block, title, variants):
        a = block[0].address
        if a == 0x46D939:
            self.run(index, block, 9)
        return super().compare_block(out, index, block, title, variants)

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
                (0x4A0000, 0x80000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        if variant == 9:
            # Synthetic overflow in the clock mixer's first ADC CX,word.
            s[2] = 0xFFFE
            self.seed(0x4C1A24, struct.pack("<3H", 0x5555, 3, 0xFFFF))
        # Valid object bases, positive divisors, a nonempty army and a
        # positive logarithm argument. Never overwrite the LE code object.
        if a in (0x4055BA, 0x461797, 0x4617CF):
            words(0x4F045E, 0x01000000)
        if a == 0x40B0BB:
            words(0x4FD2FF, 0x01000000)
            words(s[6] - 16, 0x12000)
        if a == 0x40EE79:
            words(s[0] + 0xCF4F, 0x01000000)
        if a in (0x41E32A, 0x441DA3):
            s[0] = 0x13000
        if a in (0x426183, 0x45751F, 0x45BE12):
            self.seed((s[0] if a == 0x426183 else 0) + 0x11, bytes([2]))
        if a == 0x43A850:
            words(0x1B, 0x00020000)
        if a == 0x44068C:
            words(s[6] - 0xFC, 1, 1)
        if a == 0x4924BC:
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))
        if a == 0x487B44:
            words(0x5191CC, 100)
        if a == 0x48D755:
            s[5] = 0
        # Watcom far procedures return to the flat code selector after
        # removing their locals and restoring the saved registers.
        sp = s[7]
        if a in (0x401C74, 0x401DE8, 0x46AB3E, 0x46ABE2, 0x482FD1):
            words(s[6], 16, 16, 16, 16)
            words(s[6] + 48, BASE, 8, 0x202)
        if a in (0x482FD1, 0x482F97):
            words(0x4D0C64, 16, sp)
        if a == 0x482F97:
            words(s[6], 16, 16, 16, 16)
            words(0x4D023C, BASE, 8)
        if a in (0x46A91E, 0x46A9A0):
            words(sp + 8, 16, BASE, 8)
        if a in (0x46F0B8, 0x46F0BB, 0x482FED):
            words(sp, BASE, 8, 0x202)
        if a == 0x482168:
            words(0x4D00A0, sp, 16)
            words(sp + 28, 16, 16, BASE, 8, 0x202)
        if a == 0x48BC64:
            words(sp, 16, 16)
            words(sp + 52, BASE, 8, 0x202)
        if a == 0x482156:
            words(0x4D00A6, BASE, 8)
        if a == 0x482EDC:
            words(0x4D0256, 16)
        if a == 0x4929AA:
            words(0x2A, 16)
            words(0x1C, sp)


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "HEROES.EXE", 9)

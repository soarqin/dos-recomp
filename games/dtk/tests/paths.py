"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze, block_key


class Compare(Probe):
    module = "dtk"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60, 0xa000)
    masked_ops = ("aam", "rol")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        # Object base, calculation operands and jump indices.
        if a in (0x4086D2, 0x490382, 0x490466):
            s[0] = 0x16000
        if a == 0x412CAC:
            words(sp + 0x684, 1)
        if a == 0x46A528:
            words(s[6] + 0x3A, 1)
            words(s[6] + 0x4E, 8)
        if a in (0x43CBCA, 0x507FAA, 0x607EBA):
            s[0] = 0
        if block[0].mnemonic == "jmp" and "ebx*4" in block[0].op_str:
            s[1] = 0
        if a in (0x49D351, 0x53C9C1, 0x63C771):
            s[5] = 0
        # Shared Miles IRQ frames and saved far return addresses.
        for start, data in ((0x443AB8, 0x4BBB5A), (0x50EE98, 0x553802), (0x60EDA8, 0x6437AA)):
            if a == start:
                words(data, 16)
            if a - start in (0xBB, 0xF5):
                words(data + 0xA0E, 16, sp)
                words(data - 26, BASE, 8)
                words(s[6], 0, 0, 16, 16, *([0] * 8), *irq)
            if a == start + 0x111:
                words(sp, *irq)
        if a in (0x44EF4B, 0x525A3B, 0x62594B):
            words(sp + 0x74, BASE, 8)
        if a in (0x49EF04, 0x53F0EC, 0x63EE9C):
            words(0x2A, 16)
            words(0x1C, 0x39000)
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
                (0x4B0000, 0x40000),
                (0x550000, 0x20000),
                (0x640000, 0x20000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "DTK", 7, key=block_key)

"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, DEAD, analyze


class Compare(Probe):
    module = "super"
    base = BASE
    selectors = ()
    fpu_compare = 0
    write_limit = 1024
    repeat_limit = 2048

    def __init__(self, library, image):
        super().__init__(library, image)
        self.put(0x477287, struct.pack("<5H", 16, 16, 16, 16, 16))
        self.put(0x48591C, struct.pack("<4H", 80, 25, 32, 16))

    def fixture(self, block, variant, s):
        a = block[0].address
        # Supply missing caller state for division, floating point arguments,
        # protected-mode callbacks and ISR epilogues.
        if a == 0x42BCF4:
            self.seed(0x18, struct.pack("<i", -1))
        if a in (0x430ABB, 0x4625E7):
            s[0] = 0x1000
        if a == 0x462A28:
            s[0] = 1
        if a == 0x468D59:
            self.seed(s[7], struct.pack("<dd", 2, 4))
        if a in (0x432910, 0x437988):
            self.seed(
                s[6] if a == 0x437988 else s[7],
                struct.pack("<15I", 0, 0, 16, 16, *([0] * 8), BASE, 8, 0x202),
            )
        if a == 0x4319B7:
            self.seed(s[6], struct.pack("<4I", 0, 16, BASE, 8))
        if a == 0x45D3D4:
            s[0], s[3] = BASE, 8
            self.seed(s[6], struct.pack("<13I", 0, 0, 16, 16, *([0] * 8), 0))
        if a == 0x4666BE:
            self.seed(0x2A, struct.pack("<H", 16))
            self.seed(0x1C, struct.pack("<I", 0x39000))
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
                (0x47B000, 0xAA00),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SUPER.EXE", 7, skip=DEAD)

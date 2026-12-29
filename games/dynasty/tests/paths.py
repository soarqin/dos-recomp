"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "dynasty"
    base = BASE
    idtr = IDTR
    selectors = (0x60, 0xa000)
    masked_ops = ("aam", "rol")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        # Valid object and tile indices in the game and graphics routines.
        if a in (0x4041C5, 0x41BA25):
            s[0] = 0x16000
        if a in (0x417CF8, 0x419200, 0x419D7F, 0x419DDE, 0x42C7C9, 0x45111E):
            s[4:7] = [4, 8, 2]
        if a == 0x42AD39:
            words(sp, 0, 16, BASE, 8)
        if a in (0x4360C3, 0x442766):
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a in (0x43F330, 0x43F346):
            words(sp, 0, 0, 16, 16, *irq)
            words(0x46AF48, BASE, 8)
        if a == 0x442FE2:
            words(0x5050B8, 11025)
        if a == 0x44A0B0:
            # Watcom restores the saved SS:ESP and DS after DOS EXEC.
            words(0x46BC78, sp, 0x100010)
            words(sp, 16, 16, s[6])
        if a in (0x44A929, 0x44A998):
            words(sp, 16, 16, *([0] * (8 if a == 0x44A929 else 11)), *irq)
        if a == 0x449D81 or (0x44B400 <= a < 0x44C000 and block[0].mnemonic == "jmp"):
            s[1] = 1
        if a == 0x44C489:
            s[5] = 0
        if a == 0x44E4FA:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a in (0x44E99B, 0x44ECEC, 0x450C83):
            self.seed(0x505288, struct.pack("<4H", 640, 480, 80, 25))
        if a in (0x44F0D1, 0x44FE78, 0x4504DD):
            words(0x46BB37, 0x100010)
            words(0x46BB41, 0x14000, 0x18000)
            words(sp, 16, 16)
        if a == 0x44FD48:
            s[3] = 512
        if a == 0x450D27:
            s[0] = 1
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
                (0x460000, 0xA0000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "GAME.EXE", 7)

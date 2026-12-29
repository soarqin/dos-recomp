"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze, block_key


class Compare(Probe):
    module = "tsc"
    base = BASE
    idtr = IDTR
    write_limit = 8192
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
                (0x444000, 0xa0000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        # Interior pointers to C++ objects, a WAV sample rate, the
        # high half of a dividend, and a saved flat stack for longjmp.
        if a in (0x4214F4, 0x4221C8, 0x422217, 0x423D4C):
            s[0] = 0x18088
        if a == 0x42B6B0:
            words(0x4E4774, 10000)
        if a == 0x4326E1:
            s[5] = 0
        if a == 0x4341F4:
            # printf takes log10 of a normalized, positive mantissa.
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))
        if a == 0x433DAE:
            words(s[7], 0, 0x14000)
            words(0x1402A, 16)
            words(0x1401C, s[7])
        # Watcom far procedures return to the flat code selector after
        # removing their locals and restoring the saved registers.
        sp = s[7]
        last = block[-1]
        if last.mnemonic == "retf":
            for i in block:
                if i.mnemonic == "pop":
                    if i.op_str == "ds":
                        words(sp, 16)
                    sp += 4
                elif i.mnemonic == "push":
                    sp -= 4
                elif i.mnemonic == "add" and i.op_str.startswith("esp,"):
                    sp += i.operands[1].imm
            words(sp, BASE, 8)
        if last.mnemonic == "call" and last.op_str == "ptr [esi + 0x24]":
            words(s[4] + 0x24, BASE, 8)
        if a == 0x413C86:
            s[4] = 0
            words(0x442748, BASE, 8)
        if a == 0x422263:
            words(sp + 0x20, BASE, 8)
        if a == 0x42760B:
            words(0x442C14, BASE, 8)
        if a == 0x501A6B:
            words(0x510594, BASE, 8)  # Previous INT 1Ch vector in INTRO.
        if a in (0x427612, 0x501A72):
            words(sp, 0, 0, 16, 16, *([0] * 8), BASE, 8, 0x202)


def check(exe, game, report):
    image, _, _, blocks, _, _ = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "MAIN.EXE", 9, key=block_key)

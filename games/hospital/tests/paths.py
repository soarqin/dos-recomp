"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "hospital"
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
        # Watcom's FDIV self-test always enters from 004DB4A7. Reproduce its
        # two doubles instead of giving FNSTSW a divide-by-zero exception.
        if a == 0x4DB4D5:
            words(sp, 0x80000000, 0x4147FFFF, 0xC0000000, 0x4150017E)
        if a in (0x459FDC, 0x49BA6F, 0x4CA4AA, 0x4D23F9, 0x4D381A, 0x4D3846, 0x4D3872, 0x4D389E):
            if a == 0x4D23F9:
                s[1], s[2] = sp, 16
            words(sp, 0, 0, 16, 16, *([0]*8), *irq)
        if a == 0x47C350:
            words(sp, BASE, 8)
        if a == 0x4ABEA2:
            words(0x5608CE, BASE, 8)
        if a == 0x4ABEB4:
            words(0x5608C8, sp, 16)
            words(sp, *([0]*7), 16, 16, *irq)
        if a in (0x4BBC4A, 0x4BBD46, 0x4D06F0):
            words(0x59E016 if a == 0x4D06F0 else 0x560CE8, BASE, 8)
        if a in (0x4BBE29, 0x4BBE69):
            words(0x56171C, 16, sp)
            if a == 0x4BBE29:
                words(0x560CEE, BASE, 8)
                words(s[6], 0, 0, 16, *([0]*8), 16)
            else:
                words(s[6], 0, 0, 16, *([0]*8), 16, *irq)
        if a == 0x4BBE85:
            words(sp, 16, *irq)
        if a == 0x4D5174:
            words(sp, 16, 16, *([0]*11), *irq)
        if a == 0x4D909E:
            words(sp, 0, 0x20000)
            words(0x2002A, 16)
            words(0x2001C, sp)
        if a == 0x4D9482:
            words(s[6], 0, 0, 16, 16, *([0]*6), BASE, 8)
            s[0], s[3] = BASE, 8
        if a in (0x436C94, 0x436D68):
            s[6] = 12
        if a == 0x49A5C4:
            words(sp + 0x9C, s[6] + 12)
        if a in (0x4C6ECA, 0x4C6FA1):
            s[1] = s[5] + 16
        if variant in (1, 2):
            s[:6] = [16, 8, 1, 16, 8, 16]
        if variant == 2:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(struct.pack("<I", i % 19 + 1) for i in range(512))
                self.seed(at, data)
        if variant == 3:
            s[:7] = [0x12000, 0x13000, 0x11000, 0x14000, 0x18000, 0x1A000, 0x30000]
        if variant == 4:
            s[:7] = [128, 128, 128, 128, 128, 128, 128]
        if variant == 5:
            s[:7] = [1, 1, 1, 0, 1, 1, 1]
        if variant == 6:
            self.seed(0, bytes([1])*0x1000)
            self.seed(0x17F00, bytes([1])*0x3000)
            self.seed(0x2FF00, bytes([1])*0x1000)
            self.seed(0x37F00, bytes([1])*0x1000)
        if variant == 7:
            s[:7] = [1, 1, 1, 0, 1, 1, 1]
            self.seed(0, bytes([1])*0x1000)
        if variant == 8:
            s[:7] = [0x10000, 0x10000, 1, 0, 0x10000, 0x10000, 0x10000]
            self.seed(0xf000, bytes([1])*0x3000)
        # The default image has zero-initialized counters and dimensions.
        # Give the original routines valid denominators for the reference.
        if variant == 9:
            for field in (0x564AE0, 0x56555A, 0x566E60, 0x59AF3C):
                words(field, 2 << 16)
            for field in (0x57058C, 0x566E5C, 0x566EBE, 0x56FA88, 0x56FBED,
                          0x587EE4, 0x587EE8, 0x598F2C, 0x59D47C):
                words(field, 120)
            self.seed(0x5656AF, bytes([2])*5)
            self.seed(0x566729, bytes([2])*3)
            self.seed(0x56F6F7, bytes([64, 32]))
            words(0x564F58, 32)
            if a == 0x48E304:
                words(s[0]*0x1259 + 0x1E6, 2)
            if a in (0x43305F, 0x4330F4, 0x43375B):
                words((s[4] if a == 0x43375B else s[2]) + 0x28, 120)
            if a in (0x44369A, 0x44713C, 0x448870):
                words(0x1F1, 100)
            if a == 0x474E58:
                words(0x738, 10)
                words(sp + 0x28, 100)
            if a == 0x47D802:
                s[6] = 0
                words(4, 0x2020)
            if a == 0x4D6C65:
                s[5] = 0


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "HOSPITAL.EXE", 10)

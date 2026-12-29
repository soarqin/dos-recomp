"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn import x86_const as x

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "loak"
    base = BASE
    idtr = IDTR
    masked_ops = ("aam", "rol")

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        saved = [0, 0, 16, 16] + [0] * 8
        # Combat rating divisors, unit/class and inventory references.
        if a in (0x415536, 0x4155D8, 0x415645, 0x4157BB):
            words(0x5687F0, 0x12000)
            self.seed(0x121AC, struct.pack("<10H", *range(1, 11)))
            words(s[6] - 0x28, 0x14000)
            words(0x14004, 1)
        if a in (0x41779E, 0x459EF5, 0x45CC74):
            words(0x568874, 0x16000, 0x17000)
            words(0x16011, 1)
            words(0x5688A0, 0x18000)
            words(4, 1)
            words(6, 1)
            words(0xB7, 100)
        if a == 0x439C3D:
            words(s[0] + 0x14, 0xFFFFFFFF)
            words(0x5688A0, 0x18000)
        # Use small in-range indices for library jump tables.
        if a in (0x486A35, 0x49F0EC, 0x4A6803, 0x4A701D, 0x4C1A30, 0x4E01E4, 0x500F3A) or (
            0x4D7EA7 <= a <= 0x4D891D and block[0].mnemonic == "jmp"
        ):
            s[0] = s[1] = s[4] = 1
        if a == 0x48DC3F:
            s[1] = 0x101
        if a == 0x49A1B5:
            s[4], s[3] = s[5] + 16, 0x12000
        if a == 0x49D4F9:
            words(sp, 0, s[6], 16)
            words(s[6] + 16, 0x14000, 0x15000)
        if a in (0x49EB71, 0x49EB87, 0x49EB9A):
            s[0], s[2], s[3] = 0, 10, 52
        if a in (0x4D8FE6, 0x510295):
            s[5] = 1
        # Banked spans require SI <= CX before REP STOSB.
        if a in (0x4E36B4, 0x4E38AF, 0x4E3FF5):
            s[4] = 1
        # MGL switches to a private stack on interrupt entry.
        if 0x49D7B0 <= a <= 0x49DBB7:
            words(0x52D1AC, 16)
            words(0x5302DE, 16)
            for stack in (0x52E6B4, 0x52FAC4, 0x52FECC, 0x5302D4, 0x52EABC):
                words(stack, 0x39000, 16)
            for dest in (0x5303F4, 0x5303FC, 0x530404):
                words(dest, BASE, 8)
            words(sp, 0x202)
            if a in (0x49D7FF, 0x49D849, 0x49D8E9):
                words(sp if a == 0x49D8E9 else 0x39000, *([0] * 8), 16, 16, *irq)
            if a == 0x49D985:
                words(sp, 16, 16, *irq)
            if a in (0x49D9CA, 0x49DA40, 0x49DAB4, 0x49DABC):
                words(sp + (40 if a == 0x49DAB4 else 0), 0, 16, 16, *irq)
            if a == 0x49DBB7:
                words(0x39000, *saved[1:], *irq)
        # Miles, Watcom and Smacker protected-mode callback frames.
        if a in (0x4BE712, 0x4BE7AA, 0x4BE8AD):
            words(0x536C48, BASE, 8)
        if a in (0x4BE990, 0x4BE9D0):
            words(0x53767C, 16, sp)
            words(0x536C4E, BASE, 8)
            words(s[6], 0, 0, 16, *([0] * 8), 16, *irq)
        if a == 0x4BE9EC:
            words(sp, 16, *irq)
        if a == 0x4D50B0:
            words(0x56F136, BASE, 8)
        if a == 0x4D63A7:
            s[1], s[2] = sp, 16
            words(sp, *saved, *irq)
        if a in (0x4D72D9, 0x4D7348, 0x50F520):
            extra = {0x4D72D9: 0, 0x4D7348: 3, 0x50F520: 2}[a]
            words(sp, 16, 16, *([0] * (8 + extra)), *irq)
        if a == 0x4FC1A2:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a == 0x5022BA:
            s[0], s[3] = BASE, 8
            words(s[6], *saved)
        if a == 0x50F18D:
            self.seed(0x5399DA, struct.pack("<HI", 16, sp))
        if a == 0x50F1A9:
            words(sp + 28, 16, 16, *([0] * 7), *irq)
        if a in (0x50F528, 0x50F530):
            words(0x53AA65, BASE, 8)
        if a == 0x50F860:
            words(sp + 4, 0x12000, BASE, 8)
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
                (0x520000, 0x60000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check_thresholds(image, keys, root):
    """Compare the two price decisions with the branches taken by real menu input."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(BASE, (len(image) + 4095) & ~4095)
    cpu.mem_write(BASE, bytes(image))
    bp = 0x18000
    cpu.mem_map(bp - 4096, 4096)
    cpu.reg_write(x.UC_X86_REG_EBP, bp)
    index = {int(key.split()[1], 16): i for i, key in enumerate(keys)}

    def price(name, start, instructions, fields, success, refused):
        for offset, value in fields.items():
            cpu.mem_write(bp - offset, struct.pack("<I", value))
        cpu.emu_start(start, 0, count=instructions)
        target = cpu.reg_read(x.UC_X86_REG_EIP)
        played = (root / name / "blocks.bin").read_bytes()
        if (target not in (success, refused) or not played[index[start]]
                or bool(played[index[success]]) != (target == success)):
            raise AssertionError(f"{name} diverged from DOS price decision at {start:08x}")

    # Increase quantity from one to two at 150 each, then test the revival fee.
    for gold in (299, 300):
        price(f"potions-{gold}", 0x47A66E, 5, {0x20: 1, 0x14: 150, 0x18: gold}, 0x47A67B, 0x47A693)
    for gold in (41, 42):
        price(f"revive-{gold}", 0x47CE0B, 3, {0x14: 42, 0x4C: gold}, 0x47CE56, 0x47CE13)


def check(exe, game, report, root):
    image, _, _, blocks = analyze(game)
    keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
    if keys != [f"loak {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    check_thresholds(image, keys, root)
    library = Compare.library(exe)
    runner = Compare(library, image)
    cpu486 = Compare(library, image, cpu=x.UC_CPU_X86_486)
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            machine = cpu486 if any(i.mnemonic == "cpuid" for i in block) else runner
            machine.compare_block(out, index, block, "LOAK.EXE", 7)
            reached.add(keys[index])
    runner.check_memory()
    cpu486.check_memory()
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached

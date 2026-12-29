"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from unicorn import x86_const as x

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze


class Compare(Probe):
    module = "shk3"
    base = BASE
    idtr = IDTR
    selectors = (0xa000, 0x40, 0x60)
    masked_ops = ("mul", "aam", "aad", "rol", "shld", "shrd")

    def execute(self, block):
        a, last = block[0].address, block[-1]
        u = self.guest
        if 0x4275F5 <= a < 0x429406 and block[0].op_str == f"dword ptr [{a:#x}], 0xa":
            # Unicorn can restart a code-page write. Bound the MOV by
            # its successor rather than counting translated attempts.
            u.ctl_remove_cache(a, last.end_address + 1)
            u.emu_start(a, last.address, count=8)
            if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                raise ValueError("Self write did not reach RET")
            u.emu_start(last.address, last.end_address, count=1)
        elif any(
            i.mnemonic.startswith("rep") or i.bytes[0] in (242, 243) for i in block
        ):
            u.ctl_remove_cache(a, last.end_address + 1)
            # Stop at the REP boundary first. With a memory hook, Unicorn
            # can otherwise lose AF on a repeated store following SUB.
            rep = next((i.address for i in block if i.bytes[0] in (242, 243)), a)
            if a != rep:
                u.emu_start(a, rep, count=len(block))
                if u.reg_read(x.UC_X86_REG_EIP) != rep:
                    raise ValueError("REP entry")
            if rep != last.address:
                u.emu_start(rep, last.address, count=80000)
                if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                    raise ValueError("rep bound")
            u.emu_start(
                last.address,
                last.end_address,
                count=80000 if not last.is_terminator and not last.is_call else 1,
            )
        else:
            super().execute(block)

    def compare_block(self, out, index, block, title, variants):
        a = block[0].address
        variant = super().compare_block(out, index, block, title, variants)
        if 0x4275F5 <= a < 0x429406 and block[0].bytes == b"\xe8\1\0\0\0":
            target = self.run(index, block, variant, patched=True)
            if target != a + 27:
                raise AssertionError(f"Second entry at {a:08x} returned {target:08x}")
            print(f"{a:08x}\tpatched\t1\t{target:08x}", file=out)
        return variant

    def fixture(self, block, variant, s, *, patched=False):
        a = block[0].address
        words = self.words
        sp = s[7]
        irq = [BASE, 8, 0x202]
        if 0x4275F5 <= a < 0x429406:
            # Return jumps overlap a self-modifying instruction. Present
            # the encoding in effect on entry to this block to both CPUs.
            live = b"".join(i.bytes for i in block)
            if patched:
                # Subsequent visits see the four-byte store made at pc+17.
                live = b"\xeb\x19\0\0"
            if self.ram[a:a+len(live)] != live:
                self.seed(a, live)
                self.guest.ctl_remove_cache(a, a+len(live))
        if a in (0x407A35, 0x42C759, 0x42C75F):
            words(sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a == 0x42A8E0:
            words(sp, 16, 0, 0, *irq)
        if a == 0x42B3F2:
            words(sp, 16, 0, 0, 0, *irq)
        if a == 0x4352DC:
            words(sp, 16, 16, *([0] * 11), *irq)
        if a in (0x400C52, 0x40B533, 0x40B58B, 0x40B608, 0x43BA5F):
            s[6] = 1  # Record or span index
        if a in (0x40EEEE, 0x40EFB3):
            words(0x4979F0, 32, 12)
        if a == 0x416DE4:
            words(0x497EE3 + s[2], 8)
        if a in (0x417FF1, 0x418169):
            words(0x498561, 3)
        if a in (0x426007, 0x42607D, 0x426284):
            words(0x442F74, 64)  # Guarded by remaining >= ECX
        if a == 0x42B215:
            words(0x443956, 14)
        if a in (0x42C73E, 0x431DCB):
            words(0x443CF0 if a == 0x42C73E else 0x444910, BASE, 8)
        if a == 0x43216C:
            words(0x444D4A, 16)
            words(0x444D80, 0x50000)
        if 0x435E1D <= a <= 0x436861 and block[-1].op_str.startswith("dword ptr cs:[ebx*4"):
            s[1] = 1
        if a == 0x436DCD:
            s[5] = 0
        if 0x438400 <= a < 0x43CC00:
            # Flat BDA / video / ROM selectors, mode and text dimensions
            self.seed(0x443EEB, struct.pack("<5H", *([16] * 5)))
            words(0x443EF5, 0x50000, 0x60000, 0x70000)
            words(0x51BD58, 640 | 480 << 16, 80 | 25 << 16)
            words(0x5004C, 80)
        if a == 0x439044:
            s[3] = 1024
        if a == 0x43B0F4:
            words(0x51BD62, 8)
        if a == 0x43947C:
            s[0] = 0
        if variant:
            s[:6] = [16, 8, 1, 16, 8, 16]
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if variant == 2:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(
                    struct.pack("<I", i % 19 + 1)
                    for i in range(512)
                )
                self.seed(at, data)
        if variant >= 3:
            s[:6] = [16, 16, 16, 0, 8, 16]
            pattern = (b"\1\0\0\0", b"\1")[variant - 3]
            for at, n in (
                (0, 0x6000),
                (0x2FC00, 0x800),
                (0x37C00, 0x800),
                (0x490000, 0x3000),
            ):
                self.seed(at, pattern * (n // len(pattern)))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    runner = Compare(Compare.library(exe), image)
    return runner.check(report, blocks, "SHK3_.EXE", 5)

"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import struct

from unicorn import UcError
from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from disasm32 import Instruction

from common.tests.paths32 import Probe
from ..generate import BASE, IDTR, analyze
from ..sprites import TILES, modules


class Compare(Probe):
    module = "ja"
    base = BASE
    idtr = IDTR
    selectors = (0x40, 0x60)
    fpu_control = 0x127F  # Watcom 53-bit precision
    write_limit = 100000
    masked_ops = ("mul",)
    rotate_counts = (", 0x10",)

    def fixture(self, block, variant, s):
        a = block[0].address
        words = self.words
        if a >= 0x5043A8:
            s[1] = 384
            words(s[7], 0x450BBE)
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
            ):
                self.seed(at, pattern * (n // len(pattern)))
        sp = s[7]
        # Saved register frames on far returns and interrupt exits.
        if a == 0x469042:
            words(s[6], 0, 0, 0, 0, 16, BASE, 8)
        if a == 0x46988D:
            words(s[6], 0, 0, 16, 16)
            words(s[6] + 48, BASE, 8, 0x202)
        if a == 0x478672:
            words(sp + 14, 16, 16)
            words(s[6], 0, BASE, 8, 0x202)
        if a in (0x48453B, 0x484575):
            words(0x4FA01C, 16, sp)
            words(0x4F95F4, BASE, 8)
            words(s[6], 0, 0, 16, 16)
            words(s[6] + 48, BASE, 8, 0x202)
        if a == 0x484591:
            words(sp, BASE, 8, 0x202)
        if a == 0x48BA68:
            words(sp, 16, 16)
            words(sp + 52, BASE, 8, 0x202)
        if a == 0x484480:
            words(0x4F960E, 16)
        # Non-empty records for percentage calculations and script division.
        if a == 0x416C7C:
            words(0x687710, 40)
        if a == 0x41E6AA:
            words(0x558198, 120)
        if a in (0x45C868, 0x45C890):
            words(0x79512C, 3)
        if a in (0x462B2D, 0x462C6D):
            words(s[6] - 0x20, 0x18000, 0, 0x18004)
            words(0x18000, 5, 10000)
        offsets = {0x45485F: 0x10, 0x455035: 0x50, 0x455257: 0x24,
                   0x455385: 0x20, 0x4579C9: 0x24}
        if a in offsets:
            words(s[6] - offsets[a], 0x18000)
            self.seed(0x18183, bytes((60, 75, 5)))
        if a in (0x4884A0, 0x488E61):
            words(0x796BFC, 120)  # Miles service rate
        if a == 0x48D559:
            s[5] = 0  # EDI:ESI / ECX must fit in EAX
        if a == 0x48F655:
            # 48F64A-48F653 bypasses FYL2X for a zero magnitude.
            self.seed(s[6] - 0x30, struct.pack("<d", 2.0))


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
    if keys[:len(blocks)] != [f"ja {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    runner = Compare(Compare.library(exe), image)
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            runner.compare_block(out, index, block, "JA.EXE", 9)
            reached.add(keys[index])
        # The tile sets overlay one another. Reload the bytes and invalidate
        # translated reference blocks before comparing each new set.
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for module, base, records in modules(game):
            runner.guest.ctl_remove_cache(base, base + 0x40000)
            if base == TILES:
                runner.put(base + 183 * 4, struct.pack("<I", list(records)[183]))
            for a, code in records.items():
                key = f"{module} {a:08x}"
                if keys[len(reached)] != key:
                    raise AssertionError(f"Sprite inventory differs at {key}")
                runner.put(a, code)
                block = []
                for pc, size, op, args in md.disasm_lite(code, a):
                    block.append(Instruction(pc, size, op, args, code[pc - a:pc - a + size]))
                    if op == "ret":
                        break
                if block[-1].mnemonic != "ret":
                    raise AssertionError(f"Missing return in {key}")
                try:
                    target = runner.run(len(reached), block, 0)
                except (UcError, ValueError, AssertionError) as e:
                    raise AssertionError(f"{key}: {e}") from e
                print(f"{key}\t0\t{len(block)}\t{target:08x}", file=out)
                reached.add(key)
    if reached != set(keys):
        raise AssertionError("Incomplete block comparisons")
    runner.check_memory()
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached

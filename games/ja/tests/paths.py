"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import ctypes as ct
import struct

from unicorn import (
    UC_ARCH_X86,
    UC_HOOK_INSN,
    UC_HOOK_INTR,
    UC_HOOK_MEM_WRITE,
    UC_MODE_32,
    UC_PROT_ALL,
    Uc,
    UcError,
)
from unicorn import x86_const as x

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from disasm32 import Instruction

from ..generate import BASE, IDTR, analyze
from ..sprites import TILES, modules

NAMES = [
    "eax",
    "ebx",
    "ecx",
    "edx",
    "esi",
    "edi",
    "ebp",
    "esp",
    "eip",
    "eflags",
    "events",
]
REGS = [getattr(x, "UC_X86_REG_" + name.upper()) for name in NAMES[:-1]]
SIZE = 0x2000000
State = ct.c_uint32 * len(NAMES)


def mask(block):
    valid = 0xED5
    for i in block:
        m = i.mnemonic
        if m in ("cmp", "sub", "add", "adc", "sbb", "neg"):
            valid = 0xED5
        elif m in ("inc", "dec"):
            valid |= 0x8D4
        elif m in ("xor", "and", "or", "test"):
            valid = 0xEC5
        elif m in ("div", "idiv"):
            valid = 0x600
        elif m in ("imul", "mul"):
            valid = 0xE01
        elif m == "rol" and i.op_str.endswith(", 0x10"):
            # OF is undefined for a multi-bit rotate. CF remains defined.
            valid &= ~0x800
        elif m in ("shl", "shr", "sar", "ror", "rcl", "rcr"):
            valid &= ~0x810
    return valid


class Compare:
    def __init__(self, library, image):
        self.probe = ct.CDLL(str(library)).probe
        self.probe.argtypes = [ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.probe.restype = ct.c_uint
        self.native = ct.create_string_buffer(SIZE)
        self.ram = ct.create_string_buffer(SIZE)
        self.guest = u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map_ptr(0, SIZE, UC_PROT_ALL, ct.addressof(self.ram))
        self.put(BASE, bytes(image))
        self.put(0x80000, struct.pack("<QQQ", 0, 0xCF9B000000FFFF, 0xCF93000000FFFF))
        self.put(0x80040, struct.pack("<Q", 0xCF93000000FFFF))
        self.put(0x80060, struct.pack("<Q", 0xCF93000000FFFF))
        u.reg_write(x.UC_X86_REG_GDTR, (0, 0x80000, 103, 0))
        for reg in (x.UC_X86_REG_DS, x.UC_X86_REG_ES, x.UC_X86_REG_SS):
            u.reg_write(reg, 16)
        u.reg_write(x.UC_X86_REG_CS, 8)
        u.reg_write(x.UC_X86_REG_FPCW, 0x127F)
        for n in range(8):
            u.reg_write(x.UC_X86_REG_FP0 + n, (1 << 63, 0x3FFF))
        # DOS/4GW also makes the PSP available as a local selector.
        self.put(0x81020, struct.pack("<Q", 0xCF93000000FFFF))
        u.reg_write(x.UC_X86_REG_LDTR, (0x18, 0x81000, 0x100, 0x8200))
        u.reg_write(x.UC_X86_REG_IDTR, (0, *IDTR, 0))
        self.context = u.context_save()
        u.hook_add(UC_HOOK_MEM_WRITE, self.write)
        u.hook_add(UC_HOOK_INTR, self.interrupt)
        u.hook_add(UC_HOOK_INSN, self.port_in, None, 1, 0, x.UC_X86_INS_IN)
        u.hook_add(UC_HOOK_INSN, self.port_out, None, 1, 0, x.UC_X86_INS_OUT)

    def put(self, a, data):
        self.ram[a : a + len(data)] = self.native[a : a + len(data)] = data

    def seed(self, addr, data):
        self.write(None, 0, addr, len(data), 0, None)
        self.put(addr, data)

    def write(self, uc, access, addr, size, value, _):
        if len(self.dirty) >= 100000:
            raise ValueError("invalid write")
        self.dirty.append((addr, self.ram[addr : addr + size]))

    def event(self, n):
        self.events = (31 * self.events + n) & 0xFFFFFFFF

    def interrupt(self, uc, n, _):
        if uc.reg_read(x.UC_X86_REG_EIP) not in self.software:
            raise ValueError(f"fault {n}")
        self.event(0x10000 + n)

    def port_in(self, uc, port, size, _):
        self.event(0x20000 + port)
        return 0x55

    def port_out(self, uc, port, size, value, _):
        self.event((size + 2) * 65536 + port)
        self.event(value)

    def run(self, index, block, variant):
        a = block[0].address
        u = self.guest
        u.context_restore(self.context)
        self.dirty = []
        self.events = 0
        self.software = {i.end_address for i in block if i.mnemonic.startswith("int")}
        s = State(4, 8, 2, 0, 0x18000, 0x1A000, 0x30000, 0x38000, a, 0x202, 0)

        def words(at, *values):
            self.seed(at, struct.pack(f"<{len(values)}I", *values))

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
        last = block[-1]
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
        u.reg_write_batch(list(zip(REGS, s)))
        try:
            # Unicorn raises UC_ERR_INSN_INVALID for a software INT 6.
            trap = next((i for i in block if i.bytes == b"\xcd\x06"), None)
            if trap:
                if a != trap.address:
                    u.emu_start(a, trap.address, count=len(block))
                if u.reg_read(x.UC_X86_REG_EIP) != trap.address:
                    raise ValueError("INT 6 entry")
                self.event(0x10006)
                u.reg_write(x.UC_X86_REG_EIP, trap.end_address)
                if last != trap:
                    u.emu_start(trap.end_address, last.end_address, count=1)
            elif any(
                i.mnemonic.startswith("rep") or i.bytes[0] in (242, 243) for i in block
            ):
                u.ctl_remove_cache(a, last.end_address + 1)
                if a != last.address:
                    u.emu_start(a, last.address, count=100000)
                    if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                        raise ValueError("rep bound")
                u.emu_start(
                    last.address,
                    last.end_address,
                    count=100000 if not last.is_terminator and not last.is_call else 1,
                )
            else:
                u.emu_start(a, last.end_address, count=len(block))
            if (
                last.mnemonic.startswith("rep")
                and u.reg_read(x.UC_X86_REG_EIP) != last.end_address
            ):
                raise ValueError("unfinished string operation")
            expected = list(u.reg_read_batch(REGS)) + [self.events]
            actual = self.probe(self.native, s)
            if actual != index:
                raise AssertionError(f"hit {actual} != {index}")
            for k, (left, right) in enumerate(zip(expected, s)):
                if (left ^ right) & (mask(block) if k == 9 else 0xFFFFFFFF):
                    raise AssertionError(f"{NAMES[k]} {left:x} != {right:x}")
            for addr, old in self.dirty:
                end = addr + len(old)
                if self.native[addr:end] != self.ram[addr:end]:
                    raise AssertionError(
                        f"memory {addr:x} {self.ram[addr:end].hex()} != {self.native[addr:end].hex()}"
                    )
        finally:
            for addr, old in reversed(self.dirty):
                self.put(addr, old)
        return s[8]


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
    if keys[:len(blocks)] != [f"ja {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    runner = Compare(
        exe.with_name("ja_probe").with_suffix(".dll" if exe.suffix else ".so"),
        image,
    )
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            for variant in range(9):
                try:
                    target = runner.run(index, block, variant)
                except (UcError, ValueError) as e:
                    # Only retry faults in the reference, never a discrepancy.
                    failure = str(e)
                    continue
                except AssertionError as e:
                    raise AssertionError(
                        f"JA.EXE {a:08x} fixture {variant}: {e}"
                    ) from e
                print(f"{a:08x}\t{variant}\t{len(block)}\t{target:08x}", file=out)
                reached.add(keys[index])
                break
            else:
                raise AssertionError(f"No reference state at {a:08x}: {failure}")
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
    # Reference writes and fixture seeds have all been rolled back. Detect
    # any remaining native-only write outside those comparison ranges.
    if runner.native.raw != runner.ram.raw:
        raise AssertionError("Guest memory did not return to its initial state")
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached

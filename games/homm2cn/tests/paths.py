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

from ..generate import BASE, IDTR, analyze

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
        elif m == "bt":
            valid &= 0x601  # Only CF is defined among the arithmetic flags.
        elif m == "aam":
            valid = 0x6C4
        elif m in ("imul", "mul"):
            valid = 0xE01
        elif m in ("shl", "shr", "sar", "rol", "ror", "rcl", "rcr", "shld", "shrd"):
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
        u.reg_write(x.UC_X86_REG_FPCW, 0x37F)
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
        if len(self.dirty) >= 80000:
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

        sp = s[7]
        irq = [BASE, 8, 0x202]
        if block[-1].mnemonic == "jmp" and "*4" in block[-1].op_str:
            s[:6] = [0] * 6
        # Real stack layouts for IRQ returns, DPMI switches and far calls.
        if a in (0x4028BC, 0x4A696E, 0x4BF36B):
            if a == 0x4BF36B:
                s[1], s[2] = sp, 16
            words(s[6] if a == 0x4A696E else sp, 0, 0, 16, 16, *([0] * 8), *irq)
        if a == 0x4A674E:
            words(sp, 0, 0, 16, BASE, 8)
        if a == 0x4AC8B2:
            words(0x4F89E8, BASE, 8)
        if a == 0x4BF98E:
            words(sp, 0, 0x20000)
            words(0x2002A, 16)
            words(0x2001C, sp)
        if a == 0x4C035C:
            words(s[6], 0, 0, 16, 16, *([0] * 6), BASE, 8)
            s[0], s[3] = BASE, 8
        # Valid creature counts, player indices and hit points.
        if a in (0x40EDFF, 0x40EE4B, 0x40EFD4, 0x417709, 0x427DAA, 0x4403A1,
                 0x440426, 0x441E07, 0x459D60):
            s[6] = 1
            s[5] = 2
        if a == 0x417FFF:
            s[2] = 0
        if a in (0x41E66D, 0x4420BE, 0x4518F6):
            s[0] = 0x10000
        if a == 0x408B96:
            words(s[0] + 0xB4F, 2 << 24)
        if a == 0x410CA2:
            words(s[4] + 0x48B, 2 << 24)
        if a == 0x415C37:
            words(0x4FE2B6, 2 << 24)
        if a in (0x425858, 0x4264C1, 0x46943B, 0x46953A):
            words(s[4] + 0xC2, 10)
        if a in (0x427777, 0x42789D):
            words(s[5] + 0x22A, 0x0202)
        if a == 0x434A24:
            words(s[6] - 0x4E, 1)
        if a in (0x43CE54, 0x43D057, 0x467480):
            s[1] = s[3] = 0x10000
        if a == 0x4439F4:
            words(0x4FDF00, 0x20000)
            words(0x20001, 3)
        if a == 0x4634B9:
            words(0x4FE978, 0x100000)
        if a in (0x464FDA, 0x468DAA):
            words(s[5] + 0x354F + s[0] * 1154 + 0xC2, 10)
        if a == 0x466822:
            words(s[4] + 0x21F, 2 << 24)
        if a in (0x4687A9, 0x46887D):
            words(s[1] + 0x3547, 2)
        if a == 0x46C14E:
            words(0x48B, 2 << 24)
        if a == 0x47192A:
            words(0x5005C0, 3)
        if a == 0x475029:
            words(0x4FF942, 120)
        # Supply finite ratios for x87 divisions.
        if a == 0x44073B:
            words(sp + 0x110, 1, 1)
        if a == 0x4685AF:
            words(sp + 0x14, 2)
            words(sp + 0x24, 1)
        if a == 0x4BBB2A:
            self.seed(sp, struct.pack("<dd", 1.0, 2.0))
        # Library tables, sample rates and bounded video spans.
        if a == 0x48C700:
            words(s[3] + 8, 2)
            words(0x503358, 16, 8)
        if a in (0x48D624, 0x48D8BF):
            words(0x5058AC, 0x100000)
        if a == 0x48DA3D:
            words(0x5058A8, 0x20000, 0x21000, 0x22000)
            words(0x22000, 1)
        if a == 0x492C98:
            s[0] = 0x4000
        if a in (0x494C4A, 0x494D21):
            s[1] = s[5] + 16
        if a == 0x4A31DE:
            words(s[4] + 0x48, 2 << 16)
        if a in (0x4A370E, 0x4A37DB, 0x4A3912, 0x4A3977):
            words(s[5] + 0x78, 2 << 16)
            words(s[5] + 0xAC, 2 << 16)
        if a == 0x4A40F5:
            words(s[6] + 0x34, 4 << 16)
        if a == 0x4AD760:
            words(s[2] + 0x40, 2, 4)
            words(s[2] + 0x18, 8)
        if a == 0x4B1605:
            words(0x506288, 120)
        if a == 0x4B9451:
            s[5] = 0
        if variant:
            s[:6] = [16, 8, 1, 16, 8, 16]
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if variant == 2:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(struct.pack("<I", i % 19 + 1) for i in range(512))
                self.seed(at, data)
        u.reg_write_batch(list(zip(REGS, s)))
        try:
            last = block[-1]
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
            elif any(i.mnemonic.startswith("rep") or i.bytes[0] in (242, 243) for i in block):
                u.ctl_remove_cache(a, last.end_address + 1)
                if a != last.address:
                    u.emu_start(a, last.address, count=80000)
                    if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                        raise ValueError("rep bound")
                u.emu_start(
                    last.address,
                    last.end_address,
                    count=80000 if not last.is_terminator and not last.is_call else 1,
                )
            else:
                u.emu_start(a, last.end_address, count=len(block))
            if last.mnemonic.startswith("rep") and u.reg_read(x.UC_X86_REG_EIP) != last.end_address:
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
    if keys != [f"homm2cn {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    runner = Compare(
        exe.with_name("homm2cn_probe").with_suffix(".dll" if exe.suffix else ".so"),
        image,
    )
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            for variant in range(3):
                try:
                    target = runner.run(index, block, variant)
                except (UcError, ValueError) as e:
                    # Only retry faults in the reference, never a discrepancy.
                    failure = str(e)
                    continue
                except AssertionError as e:
                    raise AssertionError(f"HEROES2.EXE {a:08x} fixture {variant}: {e}") from e
                print(f"{a:08x}\t{variant}\t{len(block)}\t{target:08x}", file=out)
                reached.add(keys[index])
                break
            else:
                raise AssertionError(f"No reference state at {a:08x}: {failure}")
    # Reference writes and fixture seeds have all been rolled back. Detect
    # any remaining native-only write outside those comparison ranges.
    if runner.native.raw != runner.ram.raw:
        raise AssertionError("Guest memory did not return to its initial state")
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached

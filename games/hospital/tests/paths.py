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
    if keys != [f"hospital {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    runner = Compare(
        exe.with_name("hospital_probe").with_suffix(".dll" if exe.suffix else ".so"),
        image,
    )
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            for variant in range(10):
                try:
                    target = runner.run(index, block, variant)
                except (UcError, ValueError) as e:
                    # Only retry faults in the reference, never a discrepancy.
                    failure = str(e)
                    continue
                except AssertionError as e:
                    raise AssertionError(f"HOSPITAL.EXE {a:08x} fixture {variant}: {e}") from e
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

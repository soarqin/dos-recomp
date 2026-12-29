"""Compare generated DOS/4GW blocks with the relocated instructions in Unicorn."""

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


class Probe:
    """Each port supplies its DOS layout, fixture seeds and comparison policy."""

    idtr = None
    selectors = (0x60,)
    fpu_control = 0x37F
    fpu_compare = 1
    write_limit = 80000
    repeat_limit = None

    # Additional instructions with undefined flags exercised by this port.
    # Preserve each reference suite's exact comparison mask.
    masked_ops = ()
    rotate_counts = ()

    def flag_mask(self, block):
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
            elif m == "imul":
                valid = 0xE01
            elif m in ("shl", "shr", "sar", "ror", "rcl", "rcr"):
                valid &= ~0x810
            elif m == "rol" and i.op_str.endswith(self.rotate_counts):
                valid &= ~0x800
            elif m in self.masked_ops:
                if m == "mul":
                    valid = 0xE01
                elif m in ("aam", "aad"):
                    valid = 0x6C4
                elif m == "bt":
                    valid &= 0x601
                elif m in ("rol", "shld", "shrd"):
                    valid &= ~0x810
        return valid

    def __init__(self, library, image, *, cpu=None):
        self.probe = ct.CDLL(str(library)).probe
        self.probe.argtypes = [ct.c_void_p, ct.POINTER(ct.c_uint32), ct.c_uint16, ct.c_int]
        self.probe.restype = ct.c_uint
        self.native = ct.create_string_buffer(SIZE)
        self.ram = ct.create_string_buffer(SIZE)
        self.guest = u = Uc(UC_ARCH_X86, UC_MODE_32)
        if cpu is not None:
            u.ctl_set_cpu_model(cpu)
        u.mem_map_ptr(0, SIZE, UC_PROT_ALL, ct.addressof(self.ram))
        self.put(self.base, bytes(image))
        self.put(0x80000, struct.pack("<QQQ", 0, 0xCF9B000000FFFF, 0xCF93000000FFFF))
        for selector in self.selectors:
            self.put(0x80000 + selector, struct.pack("<Q", 0xCF93000000FFFF))
        limit = max(self.selectors, default=16) + 7
        u.reg_write(x.UC_X86_REG_GDTR, (0, 0x80000, limit, 0))
        for reg in (x.UC_X86_REG_DS, x.UC_X86_REG_ES, x.UC_X86_REG_SS):
            u.reg_write(reg, 16)
        u.reg_write(x.UC_X86_REG_CS, 8)
        u.reg_write(x.UC_X86_REG_FPCW, self.fpu_control)
        for n in range(8):
            u.reg_write(x.UC_X86_REG_FP0 + n, (1 << 63, 0x3FFF))
        # DOS/4GW also makes the PSP available as a local selector.
        self.put(0x81020, struct.pack("<Q", 0xCF93000000FFFF))
        u.reg_write(x.UC_X86_REG_LDTR, (0x18, 0x81000, 0x100, 0x8200))
        if self.idtr is not None:
            u.reg_write(x.UC_X86_REG_IDTR, (0, *self.idtr, 0))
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
        if len(self.dirty) >= self.write_limit:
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

    def words(self, at, *values):
        self.seed(at, struct.pack(f"<{len(values)}I", *values))

    def execute(self, block):
        """Run the reference through the final instruction, including REP iterations."""
        u = self.guest
        a, last = block[0].address, block[-1]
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
            limit = self.repeat_limit or self.write_limit
            u.ctl_remove_cache(a, last.end_address + 1)
            if a != last.address:
                u.emu_start(a, last.address, count=limit)
                if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                    raise ValueError("rep bound")
            u.emu_start(last.address, last.end_address,
                        count=limit if not last.is_terminator and not last.is_call else 1)
        else:
            u.emu_start(a, last.end_address, count=len(block))

    def run(self, index, block, variant, **options):
        a = block[0].address
        u = self.guest
        u.context_restore(self.context)
        self.dirty = []
        self.events = 0
        self.software = {i.end_address for i in block if i.mnemonic.startswith("int")}
        s = State(4, 8, 2, 0, 0x18000, 0x1A000, 0x30000, 0x38000, a, 0x202, 0)
        try:
            self.fixture(block, variant, s, **options)
            u.reg_write_batch(list(zip(REGS, s)))
            self.execute(block)
            last = block[-1]
            if (last.mnemonic.startswith("rep")
                    and u.reg_read(x.UC_X86_REG_EIP) != last.end_address):
                raise ValueError("unfinished string operation")
            expected = list(u.reg_read_batch(REGS)) + [self.events]
            actual = self.probe(self.native, s, self.fpu_control, self.fpu_compare)
            if actual != index:
                raise AssertionError(f"hit {actual} != {index}")
            for k, (left, right) in enumerate(zip(expected, s)):
                if (left ^ right) & (self.flag_mask(block) if k == 9 else 0xFFFFFFFF):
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

    def compare_block(self, out, index, block, title, variants):
        a = block[0].address
        if variants < 1:
            raise ValueError("Expected at least one reference fixture")
        for variant in range(variants):
            try:
                target = self.run(index, block, variant)
            except (UcError, ValueError) as e:
                # Retry reference faults only. A disagreement must fail immediately.
                failure = str(e)
                continue
            except AssertionError as e:
                raise AssertionError(f"{title} {a:08x} fixture {variant}: {e}") from e
            print(f"{a:08x}\t{variant}\t{len(block)}\t{target:08x}", file=out)
            return variant
        raise AssertionError(f"No reference state at {a:08x}: {failure}")

    def check(self, report, blocks, title, variants, *, key=None, skip=()):
        keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
        if keys != [key(a) if key else f"{self.module} {a:08x}" for a in blocks]:
            raise AssertionError("Generated block map changed")
        reached = set()
        with (report / "probes.tsv").open("w", encoding="ascii") as out:
            print("address\tfixture\tinstructions\tnext", file=out)
            for index, (a, block) in enumerate(blocks.items()):
                if a not in skip:
                    self.compare_block(out, index, block, title, variants)
                    reached.add(keys[index])
        self.check_memory()
        print(f"Matched {len(reached)} compiled blocks with x86 reference states")
        return reached

    def check_memory(self):
        # Detect native-only writes outside the regions restored after each fixture.
        if self.native.raw != self.ram.raw:
            raise AssertionError("Guest memory did not return to its initial state")

    @classmethod
    def library(cls, exe):
        return exe.with_name(cls.module + "_probe").with_suffix(".dll" if exe.suffix else ".so")

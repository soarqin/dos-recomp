"""DOS reference cases for the shell, drivers, CRT and linked overlays."""

from copy import copy

from common.tests.paths import (
    AX, BP, BX, CX, DI, DS, DX, EFLAGS, ES, FLAGS, IP, REGS, SI, SP, SS, Runner as PathRunner,
    defined_flags, put,
)

from ..generate import EMU87_RETF, MATH as LIB

COUNTS = dict(enumerate((152, 200, 79, 479, 352, 1634, 3157, 56732, 3397)))
MATH = {7: (LIB, 0xCB0, 0xC39)}
PROBE = (7, LIB, 0xF0)
MUTABLE = {(7, 0xD40, 0x2478): (0, 2)}
EXTRA = {"no-x87": [PROBE]}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


class Runner(PathRunner):
    def start(self, key, block, variant):
        op = block.ops[-1]
        if variant == "frame" and op.mnemonic == "call far" and op.op1.base == "edx":
            # The fixture's EDX fits in DX. Give the 16-bit callback builder
            # that alias without changing the instruction used for comparison.
            call = copy(op)
            call.op1 = copy(op.op1)
            call.op1.base = "dx"
            block = copy(block)
            block.ops = block.ops[:-1] + [call]
        super().start(key, block, variant)

    def math_operand(self, op, cs, ss, sp):
        # Like PUSHF, the software math interrupt saves undefined IMUL
        # flags. Staged operands have an extra far return on the stack.
        offset = sp - (6 if op.mnemonic == "patch" else 2)
        self.pushed.append((ss * 16 + (offset & 0xFFFF), FLAGS & ~defined_flags(self.ops[:-1])))
        if op.mnemonic != "patch":
            return super().math_operand(op, cs, ss, sp)
        # Place the inline operand and return address in guest memory.
        seg, ret = EMU87_RETF
        slot = ret - op.length
        assert op.raw[:2] == bytes((0xCD, op.emu87_int))
        self.dos[16 * seg + slot:16 * seg + ret] = op.raw
        sp = (sp - 4) & 0xFFFF
        put(self.dos, ss, sp, op.address + op.length, cs)
        return seg, slot + 2, sp

    def reference(self, key, block):
        _, cs, ip = key
        if key not in (PROBE, (3, 0x400, 0x15D2)):
            return super().reference(key, block)
        uc = self.uc
        at = cs * 16 + ip
        uc.ctl_remove_cache(at, at + len(block.raw))
        self.pushed = []
        if key == PROBE:
            # FNINIT and FNSTCW have no effect without an x87.
            assert block.raw[:2] == b"\xdb\xe3" and block.raw[14:18] == b"\xd9\x3e\x58\x00"
            uc.emu_start(at + 2, 0, count=25)
            assert uc.reg_read(REGS[IP]) == ip + 14
            uc.emu_start(at + 18, 0, count=27)
            assert uc.reg_read(REGS[IP]) == ip + len(block.raw)
        else:
            # BGMSEQ probes the AC bit. It is fixed at zero on a 386.
            for op in block.ops:
                assert uc.reg_read(REGS[IP]) == op.address
                uc.emu_start(cs * 16 + op.address, 0, count=1)
                if op.mnemonic == "popfd":
                    uc.reg_write(REGS[EFLAGS], uc.reg_read(REGS[EFLAGS]) & ~(1 << 18))
        return True


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    ds, ss, sp = state[DS], state[SS], state[SP]
    if key == (7, 0xAC04, 0x16DD):
        state[SI] = state[AX]  # Double the same switch index.
    if m == 1:
        if ip == 0x28F:
            state[AX] = 4096  # PIT divisor
        if ip == 0x59C:
            put(ram, ds, 0x524, sp)
            put(ram, ss, sp, 0x594)
    elif m == 2 and ip == 0x3AD:
        put(ram, ds, 0x2A8, 0x240, cs)
    elif m == 3:
        if ip in (0x11A2, 0x11B7):
            state[AX] = 2
            put(ram, ds, state[DX] + 0x1C, 4)
        if ip == 0x122F:
            put(ram, ss, sp, 0x202, 0, 0, 0x1193)
        if ip == 0x151A:
            put(ram, state[ES], state[DI], 0x2F9, cs)
    elif m == 4:
        if ip in (0x432, 0x8EC, 0xFB0):
            put(ram, ds, state[DI] + 2, 0xDCB)
            put(ram, ds, 0xDCB, *([0xDCA] * 11))
        elif ip == 0x904:
            put(ram, cs, 0x204, sp, ss)
            put(ram, ss, sp, 0x202, 0, ds, 0x23C, cs)
        elif ip == 0xE08:
            put(ram, state[ES], state[DI], 0x23C, cs)
    elif m == 5:
        if ip == 0x29CB:
            state[AX] = 1
        elif ip in (0x411A, 0x4466, 0x461C, 0x4763, 0x477B, 0x491B):
            state[CX] = 0x102
        elif ip == 0x5C8C:
            put(ram, state[ES], state[DI], 0x2368, cs)
    elif m in (6, 7, 8):
        if key in ((6, 0xD40, 0xAE55), (7, 0x422B, 0x1123), (8, 0xD40, 0xA859)):
            state[DX] = 0
        if key == (7, 0xD40, 0x39C7):
            put(ram, ss, state[BP] - 6, 0x39B1)
        elif key == (7, LIB, 0xC1C):
            # WAIT rewrites CD 3D as MOV AX, AX, then restarts there.
            put(ram, ss, sp, 0x247A, 0xD40, 0x202)
        elif cs == 0x122D and ip in (0x1117, 0x1128):
            put(ram, ds, 0x69E8, state[ES])
            put(ram, ss, state[BP] - 8, 0)
            state[AX] = 0
            put(ram, state[ES], 0x2068 if ip == 0x1117 else 0x2072, 3)
        elif key == (7, 0x3238, 0xA45A):
            put(ram, ds, 0x6A24, state[ES])
            put(ram, ss, state[BP] - 2, 0x400)
            put(ram, state[ES], 0x400, 4)
        elif key == (7, 0x3238, 0xCBE9):
            state[DI] = state[AX] = 0
        elif key == (7, 0x3238, 0xE225):
            state[SI] = 4
            put(ram, ss, state[BP] - 2, 16)
        elif key == (7, 0x7C1B, 0x4FD):
            put(ram, ss, state[BP] - 6, 1, 5)
        if variant == "frame" and block.ops[-1].mnemonic == "call far":
            # Set up the manager's ES:DI vector and a virtual method table.
            target = {6: 0x15E0, 7: 0x214E, 8: 0xEFA}[m], 0xD40
            put(ram, state[ES], state[DI], *target)
            op = block.ops[-1].op1
            if m == 7 and op.seg == "ds" and op.disp in (
                0xBAE, 0x1260, 0x13BA, 0x14FA, 0x2A1A, 0x27BC, 0x2912, 0x3168
            ):
                state[SI] = state[DI] = state[AX] = 0
                put(ram, ds, op.disp, *target)
            elif op.seg == "ds" and op.base == "bx":
                put(ram, ds, 0x101 + op.disp, *target)

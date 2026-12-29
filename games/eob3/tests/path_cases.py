"""16-bit DOS comparison states for the supported Chinese release."""

from common.tests.paths import (
    AX, BP, BX, DI, DS, DX, EFLAGS, ES, IP, REGS, SI, SP, SS, Runner as DosRunner, put,
)

COUNTS = dict(enumerate((6784, 5640, 5629, 1510, 930, 228, 737, 5, 320)))


class Runner(DosRunner):
    def reference(self, key, block):
        if key != (0, 0x133A, 0x139):
            return super().reference(key, block)
        # The host models a 386. AC is reserved on this CPU. Unicorn
        # models a later processor on which the probe can change bit 18.
        _, cs, ip = key
        start = cs * 16 + ip
        self.uc.ctl_remove_cache(start, start + len(block.raw))
        self.pushed = []
        for op in block.ops:
            assert self.uc.reg_read(REGS[IP]) == op.address
            self.uc.emu_start(cs * 16 + op.address, 0, count=1)
            if op.mnemonic == "popfd":
                flags = self.uc.reg_read(REGS[EFLAGS])
                self.uc.reg_write(REGS[EFLAGS], flags & ~(1 << 18))
        return True


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if cs == 0x200 and ip < 0x300:
        # CRT stores DGROUP here before clearing the uninitialized data.
        put(ram, cs, 0x2C4 if m == 1 else 0x291, state[DS])
    # A far startup / termination record instead of the near variant.
    if cs == 0x200 and ip in ((0x255, 0x296) if m == 1 else (0x222, 0x263)):
        put(ram, state[ES], state[BX] + 2, 0x525 if m == 1 else 0x174, cs)
    if key in ((0, 0xE9D, 0x414), (1, 0x142B, 0x40E)):
        state[DX], state[AX] = cs, ip + 3
    # BX points at a matching key, before its array of branch targets.
    switches = {
        (0, 0x200, 0xC38F): 0xC3AA, (0, 0x14CE, 0x3FC): 0x419,
        (0, 0x19E0, 0x1C5): 0x203, (0, 0x19E0, 0x230): 0x29F,
        (0, 0x1BD5, 0x29B): 0x2BE, (2, 0xB000, 0xFF2): 0x1181,
        (2, 0xB000, 0x120E): 0x12DF, (2, 0xB000, 0x1765): 0x1D08,
        (2, 0xB000, 0x22D6): 0x2358, (2, 0xB000, 0x2D1C): 0x2E2B,
        (2, 0xB000, 0x2FE1): 0x3157,
    }
    if key in switches:
        state[BX] = switches[key]
    if m == 0 and cs == 0x16FE and ip in (0x15E1, 0x160D):
        put(ram, state[SS], state[BP] + 0x34, 0)
        put(ram, state[SS], state[BP] + 0x3C, 100)
    if key == (0, 0x1869, 8):
        put(ram, 0x2385, 0x4CD0, 0x24, cs)
    if key == (0, 0x1C10, 0x5574):
        put(ram, state[ES], state[SI] + 12, 0x557F, cs)
    if key == (0, 0x1C10, 0x5A3D):
        state[DS], state[DI] = cs, 0x5A5F
    if key == (1, 0x200, 0x217B):
        put(ram, state[SS], state[BP] - 8, 0, state[ES])
    if key == (2, 0x200, 0xA39F):
        state[DX] = state[ES]
        put(ram, state[SS], state[SP], state[DS])
        put(ram, state[DS], 0, 8)
    if m == 2 and (cs, ip) in ((0x1805, 0x100), (0x196F, 0x3D),
                               (0x1A65, 0x40), (0x1AF0, 0x53)):
        skip = 4 if cs == 0x196F else 6
        put(ram, state[SS], state[SP] + skip, 0x174, 0x200)
    if key == (2, 0x1987, 0x807):
        put(ram, state[ES], state[BX] + 0x30, 0xA3, 0x1BFC)
    if key == (2, 0x1D62, 0xBC):
        put(ram, cs, 0xE, 0x174, 0x200)
    if key == (3, 0x8000, 0x630E):
        put(ram, state[ES], state[SI] + 12, 0x6319, cs)
    if key == (3, 0x8000, 0x7B0C):
        state[SI] = state[DI] = 0
        put(ram, cs, 0x1242, 1)
    if key == (5, 0x8000, 0x290):
        put(ram, cs, 0x24A, 0x298, cs)
    if key in ((0, 0x200, 0xA89C), (2, 0x200, 0xAAD2)):
        # The Borland int86x helper builds PUSH BP / INT 33h / POP BP / RETF.
        ss, bp = state[SS], state[BP]
        put(ram, ss, bp - 4, bp - 14, ss)
        put(ram, ss, bp - 14, 0xCD55, 0x5D33, 0xCB)

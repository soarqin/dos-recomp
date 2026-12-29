"""Compare real-mode paths on the relocated PLAY.BAT images."""

from common.tests.paths import (
    AX, BP, BX, DI, DS, DX, ES, FLAGS, SI, SP, SS, XMS, Runner as PathRunner, defined_flags, put,
)
from ..generate import BASES, CRT, MATH as VECTORS

COUNTS = dict(enumerate((
    99, 364, 165, 86, 1750, 1129, 1609, 3412, 16940, 14024, 3449, 3444,
)))
MATH = {m: (cs, 0x2152, 0x2152) for m, cs in VECTORS.items()}
SERVICES = {
    (m, BASES[m], ip): XMS
    for m, sites in (
        (0, (0xB56, 0xB6F, 0xB8B, 0xB93)),
        (3, (0x2F, 0xC3, 0xDC, 0x560, 0x62D, 0x68E)),
    )
    for ip in sites
}


# Re-enter the last print in each usage path and the INT 25h/26h branch
# of Borland's stack stub. Longer paths can end just before these exits.
EXTRA = {"exit": [(0, 0x200, 0xF3B), (1, 0x310, 0x10F8), (4, 0x900, 0x26A9)]}

# The sparse switch's BX points at a matching key, preceding its IP array.
KEYS = {
    (6, 0x1000, 0x748): 0x944, (7, 0x17FE, 0x167): 0x47B,
    (9, 0x1560, 0xA9D): 0xD53, (9, 0x34AF, 0xE53): 0xE81,
    (10, 0x15A5, 0x14F): 0x4AB, (11, 0x157D, 0x156): 0x491,
}
# The host supplies the previous IRQ handlers. Chain to a compiled return
# path in the same image for the isolated DOS path comparison.
CHAINS = {
    (7, 0x1742, 0x733): (0x1BD9, 0x2D0E, 0x7C6),
    (8, 0x267B, 0x785): (0x5A3C, 0xC27A, 0x79F),
    (8, 0x267B, 0x833): (0x5A3C, 0xC276, 0x84B),
    (9, 0x3DD2, 0x769): (0x507C, 0x3156, 0x783),
    (9, 0x3DD2, 0x807): (0x507C, 0x3152, 0x81F),
    (10, 0x1640, 0x73F): (0x1B75, 0x1AC4, 0x7D0),
    (11, 0x16BE, 0x741): (0x1B73, 0x1978, 0x7D2),
}


class Runner(PathRunner):
    def math_operand(self, op, cs, ss, sp):
        # Mask undefined arithmetic flags in the stacked INT frame, like PUSHF.
        self.pushed.append((ss * 16 + ((sp - 2) & 0xFFFF), FLAGS & ~defined_flags(self.ops[:-1])))
        return super().math_operand(op, cs, ss, sp)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if key in KEYS:
        state[BX] = KEYS[key]
    if key in CHAINS:
        seg, slot, target = CHAINS[key]
        put(ram, seg, slot, target, cs)
    if key == (2, 0x450, 0x116):
        # Restore the interrupted stack and pop DS before IRET.
        put(ram, cs, 0xDB, state[SS], state[SP])
        put(ram, state[SS], state[SP], state[DS], 0x172, cs, 0x202)
    if key == (4, 0x900, 0x26A9):
        state[AX] = 0x25
    # Record zero in each table has nonzero capacities and scaling factors.
    if m == 8 and cs in (0x1935, 0x375C):
        put(ram, 0x543B, 0x11, 0x0808, 8)
    if m == 8 and cs == 0x1BD3:
        put(ram, 0x5295, 0x14, 100)
        put(ram, 0x5358, 8, 10)
    if m == 9 and cs == 0x2009:
        put(ram, 0x4940, 8, 10)
    if m in CRT and cs == BASES[m]:
        # Borland startup writes the relocated data segment into the code.
        put(ram, cs, int.from_bytes(ram[cs*16+6:cs*16+8], "little"), state[DS])
        if ip in (0x222, 0x263, 0x251, 0x292, 0x23A, 0x27B, 0x255, 0x296):
            put(ram, state[ES], state[BX] + 2, 0, cs)
    if cs == VECTORS.get(m):
        # Final shift iteration, nonzero normalized divisor and valid dispatch indices.
        if ip in (0x159, 0x176):
            state[DI] = 1
        if ip == 0x1B05:
            state[DX] = 0x4000
        if ip in (0x500, 0x56A, 0x5CD, 0x636):
            put(ram, state[SS], state[BP] - 14, 0x9000)
            if ip == 0x500:
                state[DI] = 0xFFFF
            if ip == 0x5CD:
                state[SI] = 0xFFFF
        if ip in (0x22EB, 0x230F):
            state[BP] = 0
        if ip == 0x2704:
            state[BX] = 0xFFE6

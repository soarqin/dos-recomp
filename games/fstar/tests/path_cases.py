"""Compare each compiled dispatcher with the relocated DOS instructions."""

from common.tests.paths import (
    BP, BX, AX, DI, DS, DX, ES, FLAGS, SI, SP, SS, XMS, Runner as PathRunner, defined_flags, put,
)

COUNTS = dict(enumerate((1634, 5779, 19564, 3785, 979, 91, 365)))
MATH = {m: (cs, 0x2152, 0x2152) for m, cs in enumerate((0x1477, 0x4060, 0xE29), 1)}
SERVICES = {
    (m, cs, ip): XMS
    for m, (cs, offsets) in enumerate((
        (0x5C3, (0x30F, 0x459, 0x280)),
        (0xDAC, (0x2C5, 0x40F, 0x280, 0x236)),
        (0x3ABA, (0x20A, 0x260, 0x1C7, 0x181)),
        (0x83D, (0x2CA, 0x414, 0x23B)),
    ))
    for ip in offsets
}


class Runner(PathRunner):
    def reference(self, key, block):
        ok = super().reference(key, block)
        if block.ops[-1].emu87_int == 0x3E:
            # This interrupt dispatches entirely inside the guest. Unicorn's
            # hook records the vector even though it makes no host I/O call.
            assert self.log == [0x1003E]
            self.log.clear()
        return ok

    def math_operand(self, op, cs, ss, sp):
        # Like PUSHF, INT saves the preceding operation's undefined flags.
        # Compare the rest of the interrupt frame and all defined bits.
        self.pushed.append((ss * 16 + ((sp - 2) & 0xffff), FLAGS & ~defined_flags(self.ops[:-1])))
        return super().math_operand(op, cs, ss, sp)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    # A chained timer and a valid frame saved before switching stacks.
    if key == (6, 0x6000, 0xC98):
        put(ram, cs, 0x5E4, 0xAB7, cs)
    if key == (6, 0x6000, 0xCC0):
        put(ram, cs, 0x4A2, state[SS], state[SP])
        put(ram, state[SS], state[SP] + 18, 0xAB7, cs, 0x202)
    if m == 2:
        put(ram, 0, 4 * 0x3E, 0x26E0, MATH[m][0])
    if cs == 0x200:
        put(ram, cs, 0x284, state[DS])
        if ip in (0x215, 0x256):
            put(ram, state[ES], state[BX] + 2, 0x158, cs)
    # Model one atexit callback, and provide valid virtual method tables
    # for the movie player and the two Borland list controls.
    if cs == 0x200 and ip == (0x2F0, 0xBB4, 0x11FB, 0xBB4)[m]:
        put(ram, (0xC10, 0x201C, 0x55CD, 0x188E)[m], (0x92, 0x106, 0x106, 0xB6)[m],
            1, 0x158, cs)
    if key == (0, 0x6FF, 0x233):
        put(ram, state[SS], state[BP] - 28, 0, state[DS])
        put(ram, state[DS], 0, 0x146, 0x522)
    if cs == 0xADC and ip in (0x3B6, 0x3D4, 0x541, 0x57B, 0x8BD, 0x1C6C):
        off = 6 if ip == 0x1C6C else -6 if ip == 0x8BD else -8
        put(ram, state[SS], state[BP] + off, 0, state[ES])
        put(ram, state[ES], 0x3D, 0x158, 0x200, 0x158, 0x200, 0x158, 0x200)
    if key == (2, 0x384D, 0x1684):
        put(ram, state[ES], state[BX] + 0x3D, 0x158, 0x200)
    if key == (2, 0x77F, 0x802):
        state[SI] = 0
        put(ram, state[DS], 0x5B, 0x148B, 0x2874)
    # BX addresses a matching key just before the corresponding jump table.
    tables = {
        (0x972, 0x70C): 0x9DE, (0x77F, 0xC76): 0xF1B, (0xC63, 0x2F6): 0x317,
        (0x1F9E, 0x667): 0x930, (0x2033, 0xB4F): 0xBBD, (0x2B86, 0xF1): 0x2FC,
        (0x2B86, 0x1C8): 0x2EA, (0x2B86, 0x266): 0x2D8,
    }
    if (cs, ip) in tables:
        state[BX] = tables[cs, ip]
    if key == (0, 0x536, 0x40A):
        # A full 64K fill needs a real destination outside the code and stack.
        put(ram, state[SS], state[BP] - 4, 0xFFFF, 0)
        put(ram, state[SS], state[BP] + 6, 0, state[DS])
        put(ram, state[DS], 0x316, 0, state[ES])
    if key == (0, 0x6FF, 0x7A):
        put(ram, state[SS], state[BP] + 6, 0, state[DS])
        put(ram, state[DS], 0x316, 0, state[ES])
        put(ram, state[DS], 0xE, 0, 0xA000)
    if key == (2, 0x3D85, 0x438):
        put(ram, state[SS], state[BP] - 18, 0, state[DS], 0, state[ES])
    # The graphics library splits rows at a bank boundary. Put the two
    # surfaces outside the code segment and give each row a positive width.
    if cs in (0xF53, 0x3C32, 0x9E3, 0x10CC, 0xB5C, 0x3588):
        bp, ss = state[BP], state[SS]
        state[SI], state[DI], state[AX] = 8, 16, 16
        put(ram, ss, bp - 18, 32, 32, 32, 0, state[DS], 0, state[ES], 0, 0xA000)
        put(ram, ss, bp + 10, 0, state[DS], 32, 32, 32)
        if cs == 0x3588:
            state[SI], state[DI] = 32, 8
        if cs in (0xF53, 0x3C32, 0x9E3) and ip < 0x700:
            put(ram, ss, bp - 8, 0, 1, 0, 0xA000)
    if m in MATH and cs == MATH[m][0]:
        # Last shift iteration, normalized divisor and valid instruction indices.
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

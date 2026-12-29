"""Exercise compiled blocks against DOS with valid callback and numeric operands."""

from common.tests.paths import (
    AX, BP, BX, DI, DS, DX, ES, FLAGS, SI, SS, Runner as PathRunner, defined_flags, put,
)

COUNTS = {0: 562, 1: 1104, 2: 3274, 3: 15183}
EXTRA = {"disk": [(1, 0x400, 0x18B7), (3, 0x400, 0x3030)]}
MATH = {2: (0x1159, 0x2152, 0x2152), 3: (0x3FBE, 0x2152, 0x2152)}


class Runner(PathRunner):
    def math_operand(self, op, cs, ss, sp):
        self.pushed.append((ss * 16 + ((sp - 2) & 0xFFFF), FLAGS & ~defined_flags(self.ops[:-1])))
        return super().math_operand(op, cs, ss, sp)


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 1 and cs == 0x880:
        # The mode 13h frame copy needs a real 64,000-byte destination.
        put(ram, state[DS], 0xA, 0, state[ES])
        put(ram, 0xD7F, 0xA, 0, state[ES])
    if key == (1, 0x6DB, 0x3A8):
        # 64 KiB animation buffer. Keep the fill clear of code and stack.
        put(ram, state[SS], state[BP] + 6, 0, state[DS])
        put(ram, state[SS], state[BP] - 4, 0xFFFF, 0)
        put(ram, state[DS], 0x316, 0, state[ES])
    if module == 0:
        # Dispatch a resident command, a MIDI event or the end callback.
        if ip == 0x1993:
            state[AX] = 1
        if ip in (0x10D9, 0x11DE, 0x1993):
            state[DS] = cs
            if ip == 0x10D9:
                state[AX] = 0
        if ip == 0x11F6:
            put(ram, state[DS], 0x139, 0x134B, cs)
    if cs == 0x400:
        # Far CRT initializers, termination list, absolute disk I/O stub.
        if ip in (0x215, 0x256):
            put(ram, state[ES], state[BX] + 2, 0x158, cs)
        if ip in (0x305, 0x1368):
            put(ram, (0, 0xD81, 0x1D18, 0x5308)[module],
                0x92 if module == 1 else 0xD6, 1, 0x158, cs)
        if variant == 'disk':
            state[AX] = 0x25
    if (cs, ip) in ((0xECD, 0x37C), (0x3659, 0x382)):
        state[SI] = 0
        put(ram, state[SS], state[BP] + 6, 0, state[ES])
        put(ram, state[ES], 2, 0x158, 0x400)
    if cs in (0x81E, 0x38E6) and 0x600 <= ip < 0xB00:
        # The banked display helpers split a span at 64 KiB. Use separate
        # source and destination segments and a nonnegative scanline length.
        state[SI] = 0
        state[DI] = 16
        put(ram, state[SS], state[BP] - 14, 319)
        put(ram, state[SS], state[BP] - 4, 0, state[ES])
        put(ram, state[SS], state[BP] + 10, 0, state[DS], 320)
    if cs == 0x38E6 and ip in (0xE6E, 0xFB5):
        put(ram, state[SS], state[BP] - 8, 0, state[ES])
        put(ram, state[SS], state[BP] + 14, 320)
        state[SI] = 16
    if (cs, ip) == (0x3B2A, 0x434):
        put(ram, state[SS], state[BP] - 18, 0, state[DS], 0, state[ES])
    if cs == 0x32AA:
        # List widgets hold a row count and two callback pointers.
        if ip in (0x3B4, 0x3D2, 0x526, 0x7A4, 0x868, 0x19DD, 0x19F7, 0x1A26, 0x1B72):
            offset = -8 if ip < 0x500 else -6 if ip < 0x1900 else 6
            put(ram, state[SS], state[BP] + offset, 0, state[ES])
            put(ram, state[ES], 0x3D, 9, cs, 0x127, cs)
            put(ram, state[ES], 0x49, 12)
    if (cs, ip) == (0x34A3, 0x5A8):
        state[BX] = 0x89F
    if module in MATH and cs == MATH[module][0]:
        # Borland's software floating-point library uses normalized mantissas
        # and signed offsets into the table preceding the interrupt handler.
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

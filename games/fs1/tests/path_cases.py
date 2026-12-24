"""Resident FMP3 and FSMAIN path inventories."""

from common.tests.paths import AX, BX, DI, DS, ES, SI, SP, SS, put

COUNTS = {0: 1149, 1: 14951}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if not module:
        if ip == 0x4EB:
            state[DS] = cs
            state[DI] = 0  # first FM command
        elif ip == 0x3661:
            state[ES] = cs
            state[SI] = 0  # first channel writer
        elif ip == 0xC94:
            state[AX] = 0x21
            state[SI] = 0
            put(ram, state[ES], state[BX] + 3, 8)  # nonzero slide duration
        return

    if (cs, ip) in {(0x149E, 0xE59), (0x18F1, 0xB51), (0x18F1, 0xBB6),
                    (0x19B6, 0x11DD), (0x1DB2, 0x4DF), (0x26FF, 0x1651)}:
        state[DS] = 0x3903  # relocated stage and animation tables
        put(ram, state[DS], 0x4A4, 0)
        put(ram, state[DS], state[SI] + 0x24, 0)
    elif cs == 0x1C91 and ip in (0xD08, 0xD32, 0xD77):
        state[DI] = 0
        put(ram, state[DS], state[SI] + 10, 0x6C9, cs)  # menu highlight
    elif cs == 0x3846 and ip == 0x230:
        # The runtime restores SS:SP after the indirect interrupt.
        put(ram, cs, 0x1CD, state[SS], state[SP])
        put(ram, state[SS], state[SP] + 8, 0x2A, 0x1000)
    elif cs == 0x1B05 and ip == 0x10D0:
        state[BX] = 0x148E
    elif cs == 0x3733 and ip in (0xCA0, 0xCE3, 0xE73):
        state[BX] = {0xCA0: 0x10C5, 0xCE3: 0x10B5, 0xE73: 0x1021}[ip]

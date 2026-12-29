"""Block inventory for the three executables and six sound driver images."""

from common.tests.paths import AX, BP, CX, DI, DS, DX, SI, put

COUNTS = {0: 492, 1: 7272, 2: 1035, 3: 262, 4: 262, 5: 247, 6: 247, 7: 76, 8: 76}
EXTRA = {"invalid": [(m, 0x8130, 0x3E4) for m in (7, 8)]}


def images(port, game):
    for m, base, data, _, _ in port.images(game):
        yield m, base, port.runtime_code(m, base, data), *port.analyze(m, base, data)


def setup(key, block, variant, state, ram):
    module, _, ip = key
    # Provide non-overlapping segments for the full-screen copies.
    if module == 0:
        put(ram, state[DS], 0xBE, 0x4000, 0x5000, 0x6000)
        if ip == 0xA0F:
            state[SI], state[DI] = 0x4000, 0xA000
    elif module == 1:
        if ip == 0x16FD:
            state[DX], state[BP] = 1, 16
        # The real sound targets are in separate modules. Supply a resident
        # far procedure for the synthetic CALL frame and the init table copy.
        if variant == "frame":
            put(ram, state[DS], 0xD6D2, 0x41, 0x10B6)
            if ip == 0x822:
                state[DS] = 0x13BE
                put(ram, 0xCB84, 24, 0x41, 0x10B6)
        put(ram, state[DS], 0xD6F0, 0x3000, 0x4000, 0x5000, 0x6000, 0xB000, 0xC000,
            0xC801, 0xC892, 0xCA93, 0xCB84, 0x2143, 0x3AA0, 0xCDCC)
    elif module == 2:
        put(ram, state[DS], 0xBC, 0x1000, 0x2000, 0x3000, 0x4000, 0x5000, 0x6000, 0xB000, 0xC000)
        if 0x172D <= ip <= 0x190F:
            state[AX], state[CX], state[BP], state[DX] = 0x2000, 0x5000, 32, 12
    elif variant == "invalid":
        state[AX] = 0x9C  # First invalid speaker command, through the error branch.

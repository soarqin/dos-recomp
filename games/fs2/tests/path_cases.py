"""Compare the Borland program and relocatable Creative driver with DOS."""

from common.tests.paths import BP, BX, DI, DS, ES, SI, SP, SS, put
from common.tests.paths import mz_images as images

COUNTS = {0: 18278, 1: 928}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module or variant != "frame":
        return
    sparse = {(0x1119, 0x1765): 0x1A0E, (0x186B, 0x2B8): 0x694,
              (0x3021, 0xEF9): 0x1234, (0x3021, 0xF89): 0x1210}
    if (cs, ip) in sparse:
        state[BX] = sparse[cs, ip]
    if cs == 0x400 and ip in (0x24F, 0x290):
        state[ES] = 0x39BA
        state[BX] = 0x4EF6 if ip == 0x24F else 0x4F02
    if (cs, ip) == (0x400, 0x3294):
        # Borland exception handler restores a saved stack and far continuation.
        put(ram, state[SS], state[BP] - 0x8E, 0x7080, 0, state[SS])
        put(ram, state[SS], state[BP] - 0x9A, 0x13B, 0, 0x400)
    if (cs, ip) == (0x1B82, 0x275):
        # Resume from the saved stack after the real-mode interrupt thunk.
        put(ram, cs, 0x212, state[SS], state[SP])
        put(ram, state[SS], state[SP] + 8, 0x13B, 0x400)
    if cs == 0x16C4 and ip in (0xD95, 0xDBF, 0xE1E):
        state[DI] = 0
        put(ram, state[DS], state[SI] + 10, 0x6E0, cs)
    if (cs, ip) in ((0x9E3, 0x1069), (0xF90, 0x151F), (0xF90, 0x1867),
                    (0x17F5, 0x4AA), (0x1E6C, 0x1778)):
        # Stage and combat animation descriptors in the relocated DGROUP.
        state[DS] = 0x39BA
        put(ram, state[DS], 0x516, 0)
        put(ram, state[DS], state[SI] + 0x24, 0)

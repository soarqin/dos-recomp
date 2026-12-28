"""DOS reference fixtures for the resident driver, Gun'sHip and name entry."""

COUNTS = {0: 303, 1: 8719, 2: 305}


def images(port, game):
    for m, base, data, _, _, roots in port.images(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


def setup(key, block, variant, state, ram):
    from common.tests.paths import AX, BX, DS, ES, SI, put

    module, cs, ip = key
    if module == 0:
        if ip == 0x16B:
            ram[cs * 16 + 0x112] = 1  # Expire the SB220 tick divider.
        elif ip == 0x4DF:
            put(ram, cs, 0x18F, 192)  # MIDI ticks per quarter note
        elif ip == 0xD8C:
            ram[state[DS] * 16 + state[SI]] = 0xF7  # End of SysEx
    elif cs == 0x130E and ip in (0xA12, 0xA20):
        # Text drawing calls the registered per-character and end-of-line hooks.
        if ip == 0xA12:
            put(ram, state[ES], 0xE25, 0x44F, 0x1F6C)
        else:
            put(ram, state[ES], 0xE29, 0x47C, 0x1F6C)
    elif cs == 0x1EC6 and ip == 0x568:
        # First selection in the load menu.
        state[AX] = 1
        put(ram, state[DS], state[BX] + 0x1D, 0x400)
        put(ram, state[DS], 0x400, 0x1193, 0x1412)
    elif cs == 0x1412 and ip in (0x1776, 0x1A0B, 0x2062, 0x20D3, 0x1D02):
        # Select the first action in the original tables. The item effect
        # selector lives in byte 16h of the pointed-to item definition.
        state[DS] = 0x24F2
        state[AX] = 1
        if ip == 0x1D02:
            ram[state[DS] * 16 + state[SI] + 0x16] = 1

"""Exercise both compiled modules with the shared DOS path checker."""

COUNTS = {0: 215, 1: 18576}


def images(port, game):
    for module, base, data, _, _, roots in port.images(game):
        yield module, base, data, *port.analyze(module, base, data, roots)


def setup(key, block, variant, state, ram):
    from common.tests.paths import BP, BX, CX, ES, SI, SP, SS, put

    module, cs, ip = key
    if not module:
        if ip == 0x16B:
            ram[cs * 16 + 0x112] = 1  # Chain the 128th IRQ to the BIOS.
        elif ip == 0x4DF:
            put(ram, cs, 0x18F, 192)  # Nonzero MIDI division for tempo changes.
    elif cs == 0x400 and 0x5D3F <= ip <= 0x5D56:
        # farcalloc clears 64000 bytes. Give it a real destination clear of code.
        put(ram, state[SS], state[BP] - 8, 0, state[ES])
    elif cs == 0x400 and ip in (0x222, 0x263):
        # Far entries in the Borland initializer and cleanup walks.
        put(ram, state[ES], state[BX] + 2, 0x570E if ip == 0x222 else 0x93C0, cs)
    elif cs == 0x400 and ip in (0xBAF, 0x3730, 0x3802, 0x390C, 0x3A17):
        # POPA restores the caller's frame pointer before LEAVE.
        put(ram, state[SS], state[SP] + (4 if ip == 0x390C else 8), state[BP])
    elif cs == 0x400 and ip in (0x1247, 0x2C94):
        state[CX] = 0x103  # Last row, three-bit shift.
    elif cs == 0x400 and ip == 0x64A4:
        # argv construction saves DGROUP in CS and the near return in DS.
        put(ram, cs, 0x63AC, 0x5220)
        put(ram, 0x5220, 0x83AC, 0x22D)
    elif (cs, ip) == (0xD3F, 8):
        # Model a chained guest IRQ handler in place of the BIOS IRET.
        put(ram, 0x5220, 0x88F0, 0x793, 0x3984)
    elif (cs, ip) == (0x158C, 0x1B72):
        put(ram, state[SS], state[BP] - 4, 0, state[ES])
        put(ram, state[ES], 0x106, 1)  # Production rate.
        state[SI] = 1
    elif cs == 0x3A0C and ip in (0xE2, 0x10D):
        # Different source and destination intensities for the palette fade.
        ram[state[SS] * 16 + state[BP] + state[SI] - (0x36 if ip == 0xE2 else 0x66)] = 32
    elif len(block.ops) == 1 and block.raw.startswith(b"\x2e\xff\x67"):
        # The sparse switch compares keys at CS:BX and jumps via a parallel table.
        at = cs * 16 + ip
        start = at - (19 if ram[at - 3] == b"\xe9" else 18)
        if ram[start] == b"\xbb":
            state[BX] = int.from_bytes(ram[start + 1:start + 3], "little")

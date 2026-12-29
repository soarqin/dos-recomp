"""Reference paths for START and the independently relocated display driver."""

from common.tests.paths import BX, DI, DS, DX, ES, SP, SS, put, stack_slot

COUNTS = {0: 16833, 1: 738}


def images(port, game):
    for module, base, data, _, _, roots in port.images(game):
        yield module, base, data, *port.analyze(module, base, data, roots)


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module:
        return
    callback = (0x8579, 0x200)  # Borland's default far return
    if (cs, ip) == (0x200, 0xAC39):
        # Heap resize pops the old segment and copies its paragraph count.
        put(ram, state[SS], state[SP], state[DS])
        put(ram, state[DS], 0, 3)
        state[DX] = state[ES]
    elif (cs, ip) == (0x200, 0x115):
        put(ram, cs, 0x213, 0x2DA7)
    elif (cs, ip) == (0x200, 0x9876):
        put(ram, 0x2DA7, 0xF0FC, *callback)
    elif (cs, ip) == (0x200, 0x7235):
        put(ram, cs, 0x6ECD, 0xF, 0x2056)  # Chained IRQ0
    elif (cs, ip) == (0x2770, 0xB4):
        put(ram, cs, 6, 0xA96, 0x2624)  # IRET stub
    elif (cs, ip) == (0x1F0A, 0x10B0):
        state[DI] = 0  # XMS request size fits in AX after DIV
        put(ram, state[DS], 0x43, *callback)
    elif (cs, ip) in ((0x200, 0x1E6), (0x1BA5, 0x1C2), (0x2316, 0x7FA)):
        put(ram, state[ES], state[BX] + block.ops[-1].op1.disp, *callback)
    elif (variant == "frame" and block.raw.startswith(b"\x44\x44") and
          block.ops[-1].mnemonic == "retf" and block.ops[-2].mnemonic == "pop"):
        # Two INC SP instructions discard a word before the register pops.
        put(ram, state[SS], stack_slot(block.ops, state) + 2, *callback)

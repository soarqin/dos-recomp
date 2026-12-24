"""Compare the five translated MZ images with real-mode DOS paths."""

from common.dos import word
from common.tests.paths import BP, BX, DI, DS, SP, SS, put
from common.tests.paths import mz_images as images

COUNTS = {0: 360, 1: 3568, 2: 16665, 3: 16621, 4: 17447}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 1:
        # The opening copies two planes of VGA memory into a 128,000-byte
        # allocation. Keep both the direct fixtures and their callers off code.
        if cs == 0xA3E or cs == 0x600 and ip in (0x169, 0x24C, 0x2DE, 0x34F):
            put(ram, state[DS], 0xC50, 0xA000)
            put(ram, state[DS], 0x17E4, 0x5000)
            put(ram, state[DS], 0x17E8, 0x5000)
        if cs == 0x600 and ip in (0x169, 0x24C):
            put(ram, state[SS], state[SP] + 4, 0x5000)
    if variant != "frame":
        return
    if key == (0, 0x517, 0x148):
        put(ram, state[SS], state[BP] + 2, 0x118, 0x4CE)
    if module and (cs, ip) == (0x600, 0x45):
        put(ram, state[SS], state[SP], 0x46, cs)

    # The interrupt wrappers reload SS:SP from CS before popping four registers.
    restored = ((0x4CE, 0x295), (0x1135, 0x28B), (0x380D, 0x242),
                (0x390E, 0x240), (0x3B2F, 0x246))
    if (cs, ip) == restored[module]:
        put(ram, cs, block.ops[1].op2.disp, state[SS], state[SP])
        ip, cs = (0x46, 0x600) if module else (0x118, 0x4CE)
        put(ram, state[SS], state[SP] + 8, ip, cs)

    # Select the first 14-byte menu descriptor, where the checker put its callback.
    if block.ops[-1].raw == b"\xff\x58\x0a":
        state[DI] = 0
    if len(block.ops) == 1 and block.ops[0].raw.startswith(b"\x2e\xff\x67"):
        at = cs * 16 + ip
        for start in (at - 21, at - 22):
            if ram[start] == b"\xb9" and ram[start + 3] == b"\xbb":
                state[BX] = word(ram, start + 4)
                break

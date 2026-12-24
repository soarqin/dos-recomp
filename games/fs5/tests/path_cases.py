"""Compare every module with the original DOS instructions."""

from common.tests.paths import BX, DI, DS, ES, SI, SP, SS, put
from common.tests.paths import mz_images as images

COUNTS = {0: 324, 1: 2303, 2: 10752, 3: 14481, 4: 16114, 5: 16296, 6: 16219}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    # Horizontal fills fetch ES from DGROUP. A zero segment would overwrite code.
    if module:
        screen = (0, 0xDBC, 0x40A2, 0x4242, 0x42E4, 0x43E0, 0x4356)
        put(ram, state[DS], screen[module], 0xA000)
    if variant == "edge" and key == (0, 0x400, 0x65):
        # Only FSMAIN has a DOS environment.
        put(ram, state[SS], state[SP] + 2, state[ES])
    if variant != "frame":
        return
    if block.raw.startswith(b"\xfa\x2e\x8e\x16"):
        # The interrupt thunk restores SS:SP before the four saved registers.
        slot = int.from_bytes(block.raw[4:6], "little")
        put(ram, cs, slot, state[SS], state[SP])
        put(ram, state[SS], state[SP] + 8, 0x39, 0xA00 if module else 0x400)
    if block.raw.startswith(b"\x2e\xff\x67\x0a"):
        # First key of the five-way sparse dispatch.
        state[BX] = ip + 0x4CC
    if block.raw.endswith(b"\xff\x58\x0a"):
        # Highlight callbacks use 14-byte menu descriptors.
        state[DI] = 0
        put(ram, state[DS], state[SI] + 10, 0x39, 0xA00)
    if key == (5, 0x337A, 0xE6D):
        put(ram, state[DS], state[DI] + 4, 12)

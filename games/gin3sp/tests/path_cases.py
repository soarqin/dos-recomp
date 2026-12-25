"""Valid Datalight and Microsoft C frames for DOS path comparison."""

from common.tests.paths import AX, BP, BX, DS, DX, ES, SS, put, stack_slot

COUNTS = {0: 56, 1: 1739, 2: 16398, 3: 2170}

# Far-pointer local and field read as an unsigned divisor.
DIVISORS = {
    (0x821, 0x287): (2, 11), (0x821, 0x2A6): (2, 11),
    (0xCB9, 0x42C): (6, 20), (0x208D, 0x4EC): (8, 11),
    (0x29BA, 0x18A7): (8, 14), (0x29BA, 0x18BD): (8, 14),
    (0x2E16, 0x215): (24, 14), (0x310B, 0x164F): (22, 14),
    (0x302D, 0x8B4): (12, 0), (0x3334, 0xD99): (52, 77),
}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    ss, bp = state[SS], state[BP]
    if key in ((1, 0x7F5, 0x7D7), (3, 0x8E0, 0x7D5)):
        state[DX] = state[AX] = 0
        put(ram, ss, bp - 4, 10, 0)
        put(ram, ss, bp + 10, 2)
    if module != 2:
        return
    if variant == "frame" and block.raw.startswith(b"\x44\x44") and block.ops[-1].mnemonic == "retf":
        # Two INC SP instructions discard a word before the normal RETF.
        put(ram, ss, stack_slot(block.ops, state) + 2, 0x1F8, 0x600)
    if (cs, ip) in DIVISORS:
        local, field = DIVISORS[cs, ip]
        put(ram, ss, bp + local, 0x100, state[ES])
        put(ram, state[ES], 0x100 + field, 10)
    if (cs, ip) == (0x3334, 0xDF0):
        put(ram, ss, bp + 0x26, state[ES], 0x100)
        put(ram, state[ES], 0x100, 10)
    if (cs, ip) in ((0x15A8, 0x5D), (0x38CE, 0x201)):
        state[DS], state[BX] = 0x576A, 0

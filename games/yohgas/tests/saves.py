"""Menu-loadable positions derived from the two installed slots."""

from struct import pack_into, unpack_from

MAP = 0x148B
ACTORS = MAP + 0x37
STRIDE = 0x2A8
SCRIPT = MAP + 0x553F
FLAGS = SCRIPT + 0x96
WORDS = SCRIPT + 0x13B


def position(slot, x=22, y=48, facing=3, *, stage=4):
    """Move the camera, lead sprite and script position together."""
    data = bytearray(slot)
    assert len(data) == SCRIPT + 0x629
    source = unpack_from("<H", data, WORDS + 2 * 0x1A)[0]
    assert (source, stage) in ((1, 1), (4, 4), (4, 49))
    top, right, bottom = {1: (0, 79, 49), 4: (24, 99, 75), 49: (24, 37, 113)}[stage]
    assert 0 <= x < right and top <= y < bottom and 0 <= facing <= 3
    cx = min(max(0, x - 18), right + 1 - 38)
    cy = min(max(top, y - 10), bottom + 1 - 22)
    pack_into("<BB", data, MAP + 0x1F, cx, cy // 2)
    pack_into("<HH", data, MAP + 0x23, cx, cy)
    pack_into("<HH", data, MAP + 0x33, right + 1 - 38, bottom + 1 - 22)
    pack_into("<26H", data, ACTORS + 2, *([x] * 8 + [y] * 8 + [x, y] + [facing] * 8))
    if source != stage:
        pack_into("<HH", data, WORDS + 2 * 0x19, stage, stage)
    for index, value in {
        0x34: right, 0x35: bottom, 0x36: cx, 0x37: cy,
        0x49: facing, 0x4A: x, 0x4B: y, 0x4D: facing * 2,
        0x53: facing, 0x54: x, 0x55: y,
    }.items():
        pack_into("<H", data, WORDS + 2 * index, value)
    return data


def trained(slot, *, final=False):
    data = bytearray(slot)
    for i in range(5):
        start = 0x32 + 0xDF * i
        mp = 200 if i in (1, 2, 3) else 0
        pack_into("<5HI", data, start + 49, 280, 280, mp, mp, 45, 9000)
        if final:
            # Stress the 999 stat cap and give three attackers enough movement
            # to reach the boss on the first turn.
            pack_into("<10H", data, start + 64, *([999] * 10))
            data[start + 0xD3] = 18
            pack_into("<H", data, start + 0xD4, 100)
        else:
            pack_into("<10H", data, start + 64, 170, 160, 195, 195, 150, 150, 170, 150, 195, 195)
        if i == 1:
            data[start + 0x59] = 15
        if i == 3:
            data[start + 0x57] = 255
    return data


def tower(slot, *, alternate=False):
    # SC00 dispatch entry 49 loads MAP44F. Its post-dialogue branch at
    # 0494h places actor 3 (sprite 5) at (18,88) facing down.
    data = position(slot, 18, 90, 0, stage=49)
    data[FLAGS + 0x101 // 8] |= 6
    if alternate:
        data[FLAGS + 0x282 // 8] |= 4  # MAP44_05:0A6B, continue to MAP45
    data[ACTORS + 0x42] = 0
    for index in range(1, 16):
        pack_into("<H", data, ACTORS + index * STRIDE, 0)
    npc = ACTORS + 2 * STRIDE
    pack_into("<27H", data, npc, 0xD002, *([18] * 8 + [88] * 8 + [18, 88] + [2] * 8))
    pack_into("<HH", data, npc + 56, 5, 5)
    pack_into("<H", data, npc + 62, 0x5DA4)
    data[npc + 66] = 2
    return data


def village(slot, x, gold):
    """Stand outside the alchemist or item shop with a specified balance."""
    data = position(slot, x, 46, 0, stage=1)
    pack_into("<H", data, MAP - 2, gold)
    return data

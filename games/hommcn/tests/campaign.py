"""Prepare the last objective of each scenario from the game's own saves."""

from struct import pack_into


def hero(index):
    return 0xCE85 + index * 182


def town(index):
    return 0xE827 + index * 55


def overlay(x, y):
    return 0x3E6 + 10 * (x * 72 + y) + 8


def leave(data, index):
    h = hero(index)
    old = overlay(*data[h:h + 2])
    if data[old:old + 2] != bytes((0xBD, index)):
        raise AssertionError("Unexpected hero overlay")
    data[old:old + 2] = data[h + 5:h + 7]
    for i in range(32):
        visitor = town(i) + 17
        if data[visitor] == index:
            data[visitor] = 255


def move(data, index, x, y, counts=None):
    leave(data, index)
    h = hero(index)
    new = overlay(x, y)
    if data[new] not in (0, 0x1F, 0x32):
        raise AssertionError("Occupied destination")
    data[h:h + 2] = bytes((x, y))
    data[h + 5:h + 7] = data[new:new + 2]
    data[new:new + 2] = bytes((0xBD, index))
    if counts:
        pack_into("<HH", data, h + 62, *counts)
    for col in range(max(0, x - 4), min(72, x + 5)):
        for row in range(max(0, y - 4), min(72, y + 5)):
            if (col - x)**2 + (row - y)**2 <= 16:
                data[0x106DF + col * 72 + row] |= 0x11


def last_opponent(data):
    # Mirror the ownership changes observed after capturing a player's
    # only castle. Leave the final opposing player and army intact.
    for side in (2, 3):
        player = 0xF2 + side * 189
        if data[player + 19] != 1 or data[player + 86] != 1:
            raise AssertionError("Expected one hero and one castle")
        index = data[player + 22]
        leave(data, index)
        data[hero(index) - 29] = 255
        data[player + 19] = data[player + 86] = 0
        data[player + 20] = data[player + 22] = 255
        castle = data[player + 89]
        data[town(castle) - 3] = 0
        data[0x14B + data[0x148]] = castle
        data[0x148] += 1
        data[player + 89] = 255
        data[0xE3] += 1
        data[0xE4 + side] = 1


def prepare(data, stage):
    if len(data) != 77663 or data[15] != stage:
        raise AssertionError(f"Expected campaign scenario {stage}")
    index = data[0x108]
    if stage == 3:
        # The buried Eye coordinates are chosen when the map is initialized.
        move(data, index, *data[0xF29C:0xF29E])
        return
    if stage in (2, 4):
        last_opponent(data)
    if stage == 8:
        x, y = 41, 38  # One step south of Dragon City.
    else:
        target = town({1: 4, 2: 1, 4: 1, 5: 2, 6: 0, 7: 3}[stage])
        x, y = data[target], data[target + 1] + 1
        if stage == 1:
            # The approach tile held the outer guard.
            pos = overlay(x, y)
            data[pos - 7:pos - 5] = bytes((0, 255))
            data[pos:pos + 2] = bytes(2)
        if stage in (6, 7):
            # The defending hero still holds the walls after the reserve
            # stacks have been spent. In scenario 7 one stack remains.
            data[target + 2:target + 17] = bytes([255] * 5 + [0] * 10)
            if stage == 7:
                guard = hero(data[target + 17])
                data[guard + 58:guard + 62] = bytes([255]) * 4
                data[guard + 64:guard + 72] = bytes(8)
    if stage >= 5:
        h = hero(index)
        data[h + 57:h + 59] = bytes((23, 1))  # Dragons and archers
    move(data, index, x, y, (30, 100) if stage >= 5 else (190, 90))


LOAD = ((625, 490, 173), (710, 490, 174), (830, 463, 61), (910, 390, 306), (1130, 28))
ATTACK = (*LOAD, 1360, (1450, 240, 205), (1520, 240, 205), 1760)
ROUTES = {
    1: (*ATTACK, (1990, 22, 470, 1, 25), 2500, 3200, (3290, 320, 430),
        3490, (3640, 28), 3810, (3900, 28), 4120, (4210, 28), 4520),
    2: (*ATTACK, (2300, 22, 470, 1, 25), 3000, 3900, (4020, 320, 431), 4180,
        (4320, 28), 4470, (4600, 28), 4790, (4920, 28), 5110, (5260, 28), 5450),
    3: (*LOAD, 1380, (1440, 554, 388), (1550, 383, 169), 1760,
        (1890, 28), 2010, (2160, 28), 2280, (2410, 28), 2560),
    4: (*ATTACK, (2300, 22, 470, 1, 25), (2710, 22, 470, 1, 35), 3310, 4540,
        (4650, 320, 430), 4840, (4950, 28), 5150, (5270, 28), 5450,
        (5600, 28), 5800, (5900, 28), 6100),
    5: (*ATTACK, (2190, 22, 470, 1, 35), 3300, 4700, 6000, (6200, 320, 432), 6420,
        (6600, 28), 6770, (6910, 28), 7100, (7250, 28), 7450, (7600, 28), 7800),
    6: (*ATTACK, (2190, 22, 470, 1, 35), 3300, (3500, 22, 469, 1, 26), 4420, 5800,
        (6010, 320, 430), 6230, (6390, 28), 6530, (6670, 28), 6830, (6950, 28), 7130,
        (7310, 28), 7490),
    8: (*ATTACK, (1870, 28), 2070, (2570, 22, 470, 1, 34), 2870, 4100, 5510,
        (5670, 320, 430), 5880, (6010, 28), 6180, (6330, 28), 6500, (6630, 28),
        6900, (7070, 28), 7330, (7460, 28), 7660, 8340),
}
ROUTES[7] = ROUTES[6]


def check(play, run):
    slot = run / "GAMES/NEWGAME.CGM"
    for number in range(1, 9):
        data = bytearray(slot.read_bytes())
        prepare(data, number)
        slot.write_bytes(data)
        play(f"scenario {number}", *ROUTES[number])
        if number < 8:
            # Keep the unmodified victory save outside the DOS file list.
            won = run / f"GAMES/SCENWN{number:02}.CGM"
            slot.write_bytes(won.read_bytes())
            won.rename(run / won.name)

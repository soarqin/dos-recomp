"""Prepare the last turn of each stage, always starting from an in-game autosave."""

from struct import pack_into, unpack_from

from .smoke import play

LOAD = [(4600, 320, 310), (6800, 200, 350)]
UNITS = 0x1952
GRID = 0x226A
ITEMS = 0x220A


def unit(number):
    assert 1 <= number <= 62
    return UNITS + (number - 1) * 36


def place(data, number, x, y):
    at = unit(number)
    identity, old_x, old_y = unpack_from("<3H", data, at + 2)
    # The final map reserves positions for absent party members with ID zero.
    assert identity in (0, number) and data[GRID + old_y * 80 + old_x] == number
    data[GRID + old_y * 80 + old_x] = 0
    assert not data[GRID + y * 80 + x]
    data[GRID + y * 80 + x] = number
    pack_into("<HH", data, at + 4, x, y)


def advance(start, stop, interval=600):
    return [(t, 314, 276) for t in range(start, stop, interval)]


# Enemy record, horizontal direction, last replay millisecond, visual checkpoint.
FIGHTS = {
    2: (38, 1, 52000, 32000, "abfe73cc84be5e94"),
    3: (48, 1, 61000, 38500, "175a709b4758a0f7"),
    4: (41, -1, 65000, 32000, "6dfe642692921465"),
    5: (39, -1, 57000, 38500, "d940b5b378aec259"),
    6: (34, -1, 63000, 38500, "8b229dc6e3dae68a"),
    7: (48, 1, 70000, 38500, "5efd86ad5eb9bd40"),
    8: (44, -1, 64000, 32000, "eb13001456b2ba97"),
    9: (57, -1, 59000, 44700, "836ae17e4472b59c"),
    10: (42, -1, 68000, 38500, "c836b901cdff9290"),
    12: (54, -1, 86000, 44700, "41b127461791c2c7"),
    13: (55, -1, 96000, 44700, "83ceea7f1befb0cc"),
    14: (32, -1, 270000, 38500, "c1141a1485f75378"),
}


def fight(data, stage):
    number, direction, stop, time, digest = FIGHTS[stage]
    left, top = unpack_from("<HH", data)
    x, y = unpack_from("<HH", data, unit(1) + 4)
    # Leave one open hex beside the leader and update the parallel occupancy map.
    if stage in (8, 10, 14):
        place(data, 16 if stage == 14 else 5, x - 2, y)
    place(data, number, x + direction, y)
    enemy = unit(number)
    pack_into("<H", data, enemy + 18, 1)  # one HP
    pack_into("<H", data, unit(1) + 22, 75)  # attack
    pack_into("<H", data, unit(1) + 30, 32)  # agility
    if stage >= 7:
        pack_into("<3H", data, unit(1) + 14, 25, 150, 150)  # level, max and current HP
    if stage in (4, 7):
        # The ward has fallen. Use the defenses installed at 228F:031C and 2345:02BE.
        defense, resistance = (18, 20) if stage == 4 else (23, 32)
        pack_into("<H", data, enemy + 24, defense)
        pack_into("<H", data, enemy + 28, resistance)
    if stage in (6, 7):
        pack_into("<H", data, enemy + 32, 2 if stage == 6 else 15)
    if stage == 9:
        pack_into("<H", data, enemy + 12, 39)  # transformed enemy at 23A8:0217

    px = (x - left + 1) * 32 - (y % 2) * 16
    py = (y - top) * 32 + 16
    t = 28000 if stage >= 6 else 22000
    clicks = [(t, px, py), (t + 800, 511, 290), (t + 1900, px + direction * 32, py)]
    clicks.extend(advance(t + 3500, stop))
    frames = {time: digest}
    if stage == 14:
        clicks.append((342000, 310, 275))
        frames.update({105000: "aae26c605da4fbd7", 221000: "259ef0461c6fcdc7",
                       308000: "574a094aab52cdbb", 341000: "96183094b2416eb9",
                       346000: "171b681f4ecbde94"})
    return clicks, frames


def objective(data, stage):
    if stage == 1:
        # Return the village to the party by entering (17, 25).
        remove_enemies(data, range(19, 28))
        place(data, 1, 16, 25)
        pack_into("<HH", data, 0, 7, 19)
        clicks = [(21500, 303, 207), (22200, 507, 290), (23500, 336, 207), (25500, 336, 207)]
        return clicks + advance(27000, 44000), {26900: "d261bea31255d834"}

    # Stage 11 checks the defeated guardian's class and the key in the party inventory.
    place(data, 1, 21, 39)
    pack_into("<HH", data, 0, 12, 33)
    pack_into("<H", data, ITEMS + 8, 37)
    pack_into("<H", data, unit(47) + 12, 22)
    clicks = [(28000, 304, 208), (28800, 511, 290), (29900, 336, 208), (31800, 336, 208)]
    return clicks + advance(33000, 57000), {40000: "8af7897a0505ea21"}


def campaign(exe, run):
    slot = run / "SAVE14.DAT"
    saves = {}
    for stage in range(1, 15):
        print(f"Loading prepared stage {stage}", flush=True)
        saves[stage] = slot.read_bytes(), (run / "SAVEFS.IDX").read_bytes()
        data = bytearray(saves[stage][0])
        assert len(data) == 15410 and data[4] == stage - 1
        clicks, frames = objective(data, stage) if stage in (1, 11) else fight(data, stage)
        slot.write_bytes(data)
        trace = play(exe, run, LOAD + clicks, frames)
        assert "0200 save14.dat" in trace
        if stage < 14:
            assert f"0200 stage{stage+1:02d}.map" in trace and "0300 save14.dat" in trace
            assert slot.read_bytes()[4] == stage
        else:
            assert "0200 ending.msg" in trace
    return saves


def remove_enemies(data, numbers):
    for number in numbers:
        at = unit(number)
        x, y = unpack_from("<HH", data, at + 4)
        assert data[GRID + y * 80 + x] == number
        data[GRID + y * 80 + x] = 0
        pack_into("<H", data, at + 2, 0)
        pack_into("<H", data, at + 18, 0)

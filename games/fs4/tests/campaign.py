"""Prepare normal slot 1 saves from the installed maps and unit templates."""

import struct


def resource(path):
    data = path.read_bytes()
    if not data.startswith(b"SLZ1"):
        return data
    # Independent SLZ1 reader for compressed terrain and unit records.
    size = int.from_bytes(data[4:8], "little")
    history = bytearray(4096)
    src = iter(data[8:])
    result = bytearray()
    while len(result) < size:
        flags = next(src)
        for bit in range(8):
            a = next(src)
            literal = flags & (1 << bit)
            count = 1
            if not literal:
                b = next(src)
                count = 3 + (b & 15)
                a += (b & 240) << 4
            for j in range(count):
                value = a if literal else history[(a + j) % 4096]
                history[(0xfee + len(result)) % 4096] = value
                result.append(value)
            if len(result) >= size:
                break
    assert len(result) == size
    return result


def put(data, pos, *values):
    struct.pack_into(f"<{len(values)}H", data, pos, *values)


def unit(number):
    return 3686 + (number - 1) * 50


def roster(run, stage):
    raw = resource(run / f"STAGE{stage:02}.UNT")
    assert raw[:4] == b"UNIT" and len(raw) == 8 + 30 * raw[6]
    return list(struct.iter_unpack("<15H", raw[8:]))


def deploy(data, number, x, y, template):
    put(data, unit(number), 0, number, x, y, 0, 0, 90, 0,
        template[-1], 0, 0, 0, *template[2:])
    assert not data[6834 + 60 * y + x]
    data[6834 + 60 * y + x] = number


def encounter(run, original, stage, row=-1, hp=None):
    data = bytearray(original)
    terrain = resource(run / f"STAGE{stage:02}.MAP")
    width, height = struct.unpack_from("<HH", terrain, 6)
    assert len(terrain) == 48 + width * height
    x, y = (19, 13) if stage > 1 else (11, 17)
    put(data, 0, x - 9, y - 6, stage - 1)
    data[38:86] = terrain[:48]
    data[86:] = bytes(len(data) - 86)
    for j in range(height):
        start = 48 + j * width
        data[86 + j * 60:86 + j * 60 + width] = terrain[start:start + width]
    deploy(data, 1, x, y, roster(run, 1)[0])
    enemies = [t for t in roster(run, stage) if t[2] >= 13 or t[2] == 7 and stage in (3, 5, 15)]
    number = 19 + row % len(enemies)
    deploy(data, number, x, y - 1, enemies[row])
    if hp is not None:
        put(data, unit(number) + 32, hp)
    (run / "SAVE00.DAT").write_bytes(data)
    index = bytearray((run / "SAVEFS.IDX").read_bytes())
    put(index, 0, 1, stage - 1)
    (run / "SAVEFS.IDX").write_bytes(index)


def party(run, stage, weapon=46):
    # Restore named companions for story events that look up an actor by ID.
    data = bytearray((run / "SAVE00.DAT").read_bytes())
    if stage <= 15:
        weapon = 14
    put(data, unit(1) + 26, int(stage > 15), 95, 140, 140, 9400, 96, 85, 85, 90, 98)
    put(data, unit(1) + 16, weapon)
    put(data, unit(1) + 48, weapon)
    for number, (source, actor) in enumerate((
        (1, 8), (1, 2), (1, 6), (4, 3), (6, 4), (10, 5), (3, 7),
        (20, 12), (21, 11), (21, 10), (24, 9),
    ), 2):
        if stage <= 15 and number > 7:
            break
        template = next(t for t in roster(run, source) if t[2] == actor)
        deploy(data, number, 12 + number, 16, template)
    if stage == 40:
        # GAME3 17C9:16B7 uses a cross of five cells for the final opponent.
        put(data, unit(43) + 6, 11)
        for x, y in ((19, 10), (18, 11), (19, 11), (20, 11), (19, 12)):
            data[6834 + 60 * y + x] = 43
    (run / "SAVE00.DAT").write_bytes(data)


# Targets in the per-stage movement switches, including the building exit in 29.
GOALS = {1: (9, 13), 4: (6, 13), 6: (6, 4), 7: (24, 22), 9: (3, 13), 10: (21, 0),
         13: (18, 22), 14: (4, 3), 21: (22, 11), 24: (26, 0), 27: (6, 17),
         28: (24, 22), 29: (19, 31), 34: (37, 12)}


def approach(run, stage):
    data = bytearray((run / "SAVE00.DAT").read_bytes())
    x, y = GOALS[stage]
    width, height = struct.unpack_from("<HH", data, 44)
    origin = y + 1 if y < 11 or stage in (21, 27) else y - 1
    left = min(max(x - 9, 0), width - 19)
    top = min(max(y - 6, 0), height - 12)
    put(data, 0, left, top)
    move_unit(data, 1, x, origin)
    (run / "SAVE00.DAT").write_bytes(data)
    # Click within both staggered rows.
    screen_x = (x - left) * 32 + 24
    return ((21800, screen_x, (origin - top) * 32 + 16),
            (22800, 480, 270 if stage <= 15 else 250), (24000, screen_x, (y - top) * 32 + 16))


# One source record per companion. The game loads promoted sprites in
# the later chapters. Ranged weapons need a second tile of separation.
ALLIES = ((1, 0), (1, 1), (1, 2), (1, 3), (4, 0), (6, 4), (10, 0), (3, 7),
          (20, 0), (21, 0), (21, 1), (24, 0))


def duel(run, original, stage, ally, row):
    encounter(run, original, stage, row)
    data = bytearray((run / "SAVE00.DAT").read_bytes())
    source, index = ALLIES[ally]
    template = list(roster(run, source)[index])
    template[13] = 0
    if stage > 15 and template[3] in (0, 2, 4, 6, 8):
        template[3] += 1
    x, y = (11, 17) if stage == 1 else (19, 13)
    data[6834 + y * 60 + x] = 0
    deploy(data, 1, x, y, template)
    ranged = template[-1] in (20, 23, 26, 30)
    if ranged:
        move_unit(data, data[6834 + (y - 1) * 60 + x], x, y - 2)
    (run / "SAVE00.DAT").write_bytes(data)
    return 145 if ranged else 174


def move_unit(data, number, x, y):
    old_x, old_y = struct.unpack_from("<HH", data, unit(number) + 4)
    assert data[6834 + 60 * old_y + old_x] == number
    data[6834 + 60 * old_y + old_x] = 0
    assert not data[6834 + 60 * y + x]
    data[6834 + 60 * y + x] = number
    put(data, unit(number) + 4, x, y)


def support(run, original, stage):
    duel(run, original, stage, 2, 0)
    slot = run / "SAVE00.DAT"
    data = bytearray(slot.read_bytes())
    move_unit(data, 19, 25, 14)
    x, y = struct.unpack_from("<HH", data, unit(1) + 4)
    deploy(data, 2, x, y - 1, roster(run, 1)[0])
    put(data, unit(2) + 32, 5)
    slot.write_bytes(data)


def shop(run, original, stage, gold):
    encounter(run, original, stage)
    slot = run / "SAVE00.DAT"
    data = bytearray(slot.read_bytes())
    # Terrain type 5 and a nonempty stock list at DS:10BC + 8 * (stage - 1).
    x, y = {11: (19, 5), 23: (33, 16), 35: (33, 3), 36: (27, 15)}[stage]
    left, top = min(19, x - 9), max(0, min(12, y - 6))
    put(data, 0, left, top, stage - 1, gold)
    move_unit(data, 1, x, y)
    slot.write_bytes(data)
    return (21800, (x - left) * 32 + 24, (y - top) * 32 + 16)

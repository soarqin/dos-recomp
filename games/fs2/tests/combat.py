"""Set up tactical saves using the installed roster and the game's two position tables."""

import struct

from .smoke import MENU, SYSTEM, clicks, field, play

# Record numbers start at one. The second position table contains the same
# numbers at the corresponding map tiles, with a fixed stride of 80.
GRID = 9634
ATTACK = field(1) + clicks((14700, 300, 207), (15300, 505, 270), (15900, 305, 173))


def unit(number):
    return 6486 + 50 * (number - 1)


def put(data, pos, *values):
    struct.pack_into(f"<{len(values)}H", data, pos, *values)


def move(data, number, x, y):
    offset = unit(number)
    old_x, old_y = struct.unpack_from("<HH", data, offset + 4)
    assert data[GRID + old_y * 80 + old_x] == number and not data[GRID + y * 80 + x]
    data[GRID + old_y * 80 + old_x] = 0
    data[GRID + y * 80 + x] = number
    put(data, offset + 4, x, y)


def deploy(data, number, x, y, template):
    # UNT stores x/y, character, class, level, stats and equipment.
    pos = unit(number)
    put(data, pos, 0, number, x, y, 0, 0, 100 if number < 19 else 90, 0,
        template[-1], 0, 0, 0, *template[2:])
    assert not data[GRID + 80 * y + x]
    data[GRID + 80 * y + x] = number


def roster(run, stage):
    raw = (run / f"STAGE{stage:02}.UNT").read_bytes()
    assert raw.startswith(b"UNIT") and len(raw) == 8 + 30 * int.from_bytes(raw[6:8], "little")
    return list(struct.iter_unpack("<15H", raw[8:]))


def duel(run, original, ally=1, enemy=19, hp=None, xp=None):
    data = bytearray(original)
    if ally != 1:
        x, y = struct.unpack_from("<HH", data, unit(ally) + 4)
        move(data, 1, 23, 37)
        move(data, ally, 23, 39)
        move(data, 1, x, y)
    move(data, enemy, 23, 37 if ally in (7, 9) else 38)
    if hp is not None:
        put(data, unit(enemy) + 32, hp)
    if xp is not None:
        put(data, unit(ally) + 34, xp)
    (run / "SAVE00.DAT").write_bytes(data)


# Positions on each map with room above the attacker and for the full viewport.
POSITIONS = ((29, 9), (19, 52), (17, 7), (25, 14), (11, 7), (17, 10), (10, 16),
             (19, 11), (24, 7), (10, 15), (21, 7), (17, 13), (20, 7), (16, 8),
             (29, 16), (10, 18))


def encounter(run, original, stage, row=-1, hp=None):
    data = bytearray(original)
    terrain = (run / f"STAGE{stage:02}.MAP").read_bytes()
    width, height = struct.unpack_from("<HH", terrain, 6)
    assert len(terrain) == 48 + width * height
    x, y = POSITIONS[stage - 1]
    put(data, 0, x - 9, y - 6, stage - 1)
    data[38:86] = terrain[:48]
    put(data, 44, width - 2)
    data[86:] = bytes(len(data) - 86)
    for j in range(height):
        start = 48 + j * width
        data[86 + j * 80:86 + j * 80 + width] = terrain[start:start + width]
    hero = roster(run, 1)[0]
    deploy(data, 1, x, y, hero)
    enemy = roster(run, stage)[row]
    deploy(data, 19, x, y - 1, enemy)
    if hp is not None:
        put(data, unit(19) + 32, hp)
    (run / "SAVE00.DAT").write_bytes(data)
    index = bytearray((run / "SAVEFS.IDX").read_bytes())
    put(index, 2, stage - 1)
    (run / "SAVEFS.IDX").write_bytes(index)


def attack(stage):
    _, y = POSITIONS[stage - 1]
    return field(1) + clicks((14700, 310 if y % 2 else 320, 208),
                             (15300, 505, 310 if stage == 3 else 290),
                             (15900, 320 if y % 2 else 304, 173))


def advance(t, end):
    return clicks(*[(i, 300, 190) for i in range(t, end, 390)])


def skirmishes(exe, run, original):
    # Try each of the eleven starting units. The bow and ice staff need two tiles.
    allies = (
        "85211ce72caf462f",
        "0705b289e4003435",
        "9f450b7e90dffa8b",
        "7298ab4f04640777",
        "46d81567429a1064",
        "f142ef495e91c50e",
        "54b7fddabc9ee4d5",
        "3a29d10a6096a1ee",
        "a9a095ed1775bae4",
        "14ac1c19fd624a8c",
        "38a76ce1f7330e0b",
    )
    for ally, expected in enumerate(allies, 1):
        duel(run, original, ally=ally)
        command = 270 if ally == 1 else 290
        target = 145 if ally in (7, 9) else 173
        events = field(1) + clicks((14700, 300, 207), (15300, 505, command), (15900, 305, target))
        play(exe, run, events + "27900 m 300 190 0\n", {19100: expected})

    for enemy, expected in (
        (21, "22d1856e25c7d72d"),
        (22, "b48edd5eb61f0267"),
        (29, "86f94fae1dbec212"),
        (31, "51523342a1807a19"),
        (32, "51523342a1807a19"),
        (38, "9c500e9116a91b47"),
    ):
        duel(run, original, enemy=enemy)
        play(exe, run, ATTACK + "27900 m 300 190 0\n", {24900: expected})

    duel(run, original, hp=1, xp=899)
    play(exe, run, ATTACK, {21000: "97f301014d821c7f", 27300: "0b02736be375f8ef", 34500: "d10dfcd60833776c"})
    duel(run, original, enemy=38)
    save = bytearray((run / "SAVE00.DAT").read_bytes())
    put(save, unit(1) + 32, 1)
    (run / "SAVE00.DAT").write_bytes(save)
    play(exe, run, ATTACK + advance(21000, 45700), {22000: "568ce0832e48d299", 35000: "a73bf103cb83a84c"})
    duel(run, original, enemy=38, hp=1)
    trace = play(exe, run, ATTACK + advance(20100, 79000),
                 {22100: "8b0766cdea07ef39", 45000: "c2ceb8bcc9ccf653", 79500: "f44b942a5efd221f"})
    assert "rb stage02.unt " in trace and "MIMIC 0300 save14.dat 16234" in trace

    duel(run, original)
    # Fast movement, simplified combat, animation timing and faction indicators.
    play(exe, run, SYSTEM + clicks(
        (16100, 440, 310), (17000, 250, 130), (17600, 250, 170), (18200, 250, 210),
        (18800, 250, 250), (19400, 300, 200, 2), (20000, 300, 200, 2),
        (20600, 300, 200, 2), (21200, 300, 207), (21800, 505, 270), (22400, 305, 173),
    ), {19200: "babcc1e55599dd4a", 23200: "a68ac3f7870a174c", 27900: "beb054162c453903"})
    play(exe, run, MENU + clicks((15400, 395, 230), (16100, 380, 190)) + advance(17200, 56000),
         {19800: "af67448f6cb3997c", 23100: "fa4b2f509023c799", 57000: "47fc948e1209ff82"})


def stages(exe, run, original):
    # Two-unit saves isolate the presentation, terrain and counterattack for
    # each opponent. Rows are zero-based in the corresponding stage's UNT file.
    for stage, row, time, expected in (
        (1, -1, 19200, "6bfb433bbe654e0c"),
        (2, -1, 23200, "ddf657516de19a23"),
        (2, 10, 19200, "e4381cd772b97ded"),
        (3, 8, 19200, "10eaa5acfc549de7"),
        (3, 10, 19200, "a8eeb7db976f7807"),
        (3, 16, 19200, "7776f5d6a45c742c"),
        (3, 20, 19200, "70d096d5fb40732e"),
        (4, -1, 19200, "9fa64107da74396f"),
        (5, -1, 23200, "afce9c939e41f367"),
        (6, -1, 19200, "5afa4696f3b9dcc0"),
        (6, 12, 19200, "26ca22865545769f"),
        (7, 1, 19200, "91ca85ed2fe28818"),
        (7, 2, 19200, "373443cf34bef014"),
        (7, 5, 19200, "40e86894e483aaaf"),
        (8, -1, 23200, "f67769886710206e"),
        (9, -1, 23200, "21eb49d37568feae"),
        (10, -1, 19200, "f85c2673bdb08d4e"),
        (11, -1, 23200, "7691973a27bf8470"),
        (12, 21, 19200, "5e1e54b38bd5def7"),
        (12, 23, 19200, "da811477fe4d4b0b"),
        (13, -1, 23200, "6fe824c713cf912b"),
        (14, -1, 19200, "149bf984e93dfd96"),
        (14, 6, 19200, "187d1508b7bc5266"),
        (14, 13, 19200, "a7d1e03f2e5ded1b"),
        (15, -1, 23200, "4681cede45b881df"),
        (16, -1, 23200, "735f7f6bb8b2af15"),
    ):
        encounter(run, original, stage, row)
        play(exe, run, attack(stage) + advance(16800, 30000) + "30200 m 300 190 0\n",
             {time: expected})


def ending(exe, run, original):
    # The epilogue iterates over seven pairs of allies. Restore all fourteen
    # records, including characters introduced after the opening scenario.
    encounter(run, original, 14, hp=1)
    data = bytearray((run / "SAVE00.DAT").read_bytes())
    put(data, unit(1) + 28, 35, 140, 140, 3400, 65, 47, 42, 43, 50)
    side = roster(run, 1)
    main = roster(run, 4)
    for k, record in enumerate((main[1], main[2], side[5], side[7], side[10], main[3]), 2):
        deploy(data, k, k + 12, 11, record)
    deploy(data, 8, 20, 11, roster(run, 7)[0])
    for k, row in enumerate((1, 2, 3, 9, 6, 8), 9):
        deploy(data, k, 10 + k, 14, side[row])
    (run / "SAVE00.DAT").write_bytes(data)
    trace = play(exe, run, attack(14) + advance(16800, 180000), {
        25000: "d5b01e47301e30ab",   # Boss defeat
        62000: "fe3ef0406f730ce1",   # Party statistics
        110000: "e8f93423178a4d7d",  # Credits
        181000: "03bb288822fa47d7",  # Return to TGL
    })
    assert "rb stage99.msg " in trace


def transitions(exe, run, original):
    # With the last opponent at one HP, check the subsequent stage event,
    # including changes of map and dialogue in both halves of the campaign.
    for stage, row, expected in (
        (2, -1, "0b98ce4ee5b4b9c8"),
        (4, -1, "9972c432856fcf53"),
        (5, -1, "740bdccef246df2e"),
        (6, -1, "96100d61effedf0b"),
        (7, 1, "1cafdbe0ae7e343b"),
        (8, -1, "70b899ad47124cc1"),
        (9, -1, "d8216f4c47f3c7f5"),
        (10, -1, "3b4f1e3e1504acf3"),
        (11, -1, "ce9de59a8140e21e"),
        (13, -1, "10ddb29714a9f5d1"),
    ):
        encounter(run, original, stage, row, hp=1)
        data = bytearray((run / "SAVE00.DAT").read_bytes())
        put(data, unit(1) + 28, 27, 122, 122, 2600, 56, 44, 40, 42, 45)
        (run / "SAVE00.DAT").write_bytes(data)
        play(exe, run, attack(stage) + advance(16800, 37800), {37800: expected})

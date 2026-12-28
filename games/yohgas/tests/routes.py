"""Timed DOS mouse inputs, in milliseconds from the driver launch."""

from .smoke import click, title


def menu(index):
    return title() + click(9700, 320, 42 + 24 * index)


def cold(slot):
    return menu(1) + click(10900, 300, 130 + 24 * (slot - 1)) + click(11900, 475, 100)


def field(slot=1):
    return cold(slot) + click(13100)


def command(index, slot=1):
    y = 24 + 24 * index
    return field(slot) + click(14500, 320, 200, 2) + [(15300, "m", 49, y, 0)] + click(16200, 52, y)


def taps(t, count, step, x, y):
    return [event for i in range(count) for event in click(t + i * step, x, y)]


def select(t, x, y):
    # Some lists only move their selection on a polling tick before the click.
    return [(t - 310, "m", x, y, 0)] + click(t, x, y)


def sequence(t, *points):
    return [event for i, point in enumerate(points) for event in click(t + i * 800, *point)]


def attack(t, source, destination, target, *, move=2700, strike=4900, close=10300):
    return (sequence(t, source, (194, 119), destination) + select(t + move, 340, 100)
            + click(t + strike, 235, 119) + click(t + strike + 1000, *target)
            + select(t + strike + 2100, 342, 101) + click(t + close))


def turn(t):
    return click(t, 308, 180, 2) + click(t + 650, 260, 120) + click(t + 1300, 344, 200)


def lightning(t, mage):
    return sequence(t, mage, (315, 120), (380, 120), (331, 284)) + select(t + 3500, 320, 187)


def final_battle():
    boss = (543, 296)
    return (
        cold(5) + taps(13100, 4, 390, 316, 165)
        + attack(16700, (224, 196), (511, 296), boss, move=2600, strike=4200, close=9900)
        + attack(27600, (130, 296), (543, 262), boss, strike=5000, close=10700)
        + attack(39400, (127, 260), (543, 327), boss, strike=5200, close=10600)
        + lightning(51000, (222, 226)) + click(73000) + turn(75000)
        + attack(99000, (510, 291), (450, 292), (418, 292))
        + attack(110000, (541, 258), (477, 323), (477, 354))
        + attack(121000, (542, 322), (419, 322), (417, 291))
    )


def passage():
    # MAP45 has two bends below the red carpet. Speak to the judge,
    # return to the messenger and soul, then climb back to the judge.
    climb = [
        (25000, 260, 43, 790), (26100, 524, 100, 2050), (28500, 60, 128, 2500),
        (31500, 180, 44, 1700), (34000, 528, 66, 2600), (37000, 80, 22, 1200),
        (38500, 60, 128, 2300), (41200, 167, 44, 1000), (42900, 56, 203, 700),
        (44000, 118, 64, 400), (44900, 132, 201, 800), (46200, 158, 64, 950),
        (47600, 527, 52, 2600), (50700, 418, 36, 1100), (52500, 366, 42, 3600),
    ]
    inputs = []
    for t, x, y, hold in [(15500, 255, 42, 6000), (22000, 165, 193, 180),
                          (22900, 192, 48, 1700)] + climb:
        inputs += click(t, x, y, hold=hold)
    for row in [
        (56500, 25, 305, 320, 128), (65000, 10, 340, 313, 332), (68800, 10, 320, 153, 273),
        (72500, 11, 350, 563, 258), (76700, 3, 320, 535, 246), (78200, 6, 370, 324, 275),
        (81000, 5, 370, 124, 300), (83400, 4, 310, 150, 202), (85000, 9, 340, 529, 297),
        (88400, 4, 320, 540, 245), (90000, 7, 360, 320, 272), (93000, 5, 325, 164, 287),
        (95500, 29, 361, 160, 168), (106400, 4, 320, 156, 247), (108000, 10, 359, 126, 159),
        (112000, 8, 370, 197, 50),
    ]:
        inputs += taps(*row)
    for t, x, y, hold in climb:
        inputs += click(t + 91000, x, y, hold=hold)
    inputs += taps(147500, 25, 305, 320, 128) + taps(156000, 150, 320, 320, 68)
    return [(t + 172500, *event) for t, *event in inputs]


def survey(slot):
    from .saves import position, tower, trained

    # Each row supplies a label, the fifth slot, controls and a visible checkpoint.
    yield "opening", slot, menu(0) + taps(10800, 45, 330, 454, 330), 27000
    yield "name", slot, menu(2) + click(10900) + sequence(11900, (173, 146), (460, 246)), 13721
    yield "music", slot, menu(3) + sequence(10500, (325, 278), (325, 78), (325, 281),
                                           (325, 100), (330, 198, 2)), 14601
    yield "status", slot, command(0, 2) + select(17300, 132, 81), 17900
    yield "healing", slot, command(1, 2) + click(17100, 228, 75) + select(18400, 117, 130), 19500
    yield "formation", slot, command(2, 2) + select(17300, 140, 115) + select(18200, 140, 185), 19000
    items = command(3, 2) + click(17100, 188, 50) + click(18100, 475, 100)
    yield "medicine", slot, items + select(19300, 117, 130), 20194
    yield "pond", slot, field(2) + click(14300, 543, 211, hold=1600) + taps(16400, 5, 460, 425, 325), 19100

    # First rat pack at the spring. Leave all monsters and their AI intact.
    assert position(slot, 76, 60, 1) == slot
    rats = position(slot)
    battle = field(5) + click(14300, 284, 199, hold=900)
    for i, name in enumerate(("retreat", "fast", "text")):
        settings = battle + click(17000, 300, 220, 2) + click(17700, 300 + i * 40, 120)
        yield name, rats, settings + select(18800, (345, 405, 480)[i], (200, 211, 211)[i]), 21200
    yield "walk", rats, battle + sequence(17000, (158, 199), (195, 120),
                                          (280, 200), (340, 100)), 21031
    yield "melee", rats, (battle + turn(17000) + turn(22600) + click(28200, 159, 263)
                          + click(28900, 235, 118) + click(29600, 191, 263)
                          + select(30500, 340, 101)), 33593
    for i, name in enumerate(("heal", "defend", "ward", "group", "focus", "sword", "spirit")):
        cast = battle + click(17000, 64, 198) + click(17700, 315, 120)
        aim = (410, 200) if i == 6 else (159, 199)
        spell = sequence(18500, (178 + 40 * i, 120), (320, 330), aim) + select(21600, 340, 100)
        yield name, rats if i != 3 else trained(rats), cast + spell, 23922
    yield "victory", trained(rats), battle + lightning(17000, (158, 263)) + taps(26600, 6, 370, 334, 313), 30100
    yield "defeat", tower(slot), cold(5) + taps(13100, 4, 390, 316, 165) + turn(16700), 35140
    yield "ending1", trained(tower(slot), final=True), final_battle() + taps(132000, 550, 320, 324, 320), 335000
    yield "ending2", trained(tower(slot, alternate=True), final=True), (
        final_battle() + taps(132000, 170, 320, 324, 320) + passage()), 506000


def extended(first, second):
    from .saves import position, trained, village

    # A full scan-code press, including the matching colour and a second choice.
    keys = [(2750, "k", 0, 0, 6), (2850, "k", 0, 0, 134),
            (3700, "k", 0, 0, 2), (3800, "k", 0, 0, 130)]
    yield "colour", first, keys + click(5600) + click(9600), 10900
    repeat = [(t, "k", 0, 0, 6) for t in range(2800, 5400, 500)]
    yield "retry", first, repeat + click(6500) + click(10100), 11111
    name = menu(2) + click(10900) + sequence(11700, (553, 314), (401, 242), (456, 241))
    yield "alphabet", first, name + sequence(14300, (370, 213), (429, 242), (560, 316)), 16500
    music = menu(3)
    for page in range(2):
        for i in range(11 if page == 0 else 9):
            music += select(10800 + page * 10340 + i * 940, 318, 42 + 24 * i)
    yield "jukebox", first, music + click(30600, 325, 190, 2), 31600
    yield "cancel", first, menu(1) + click(11000, 310, 130) + click(12000, 540, 100) + click(13200, 320, 130, 2), 14200
    yield "empty", first, cold(4) + click(13900, 320, 200, 2), 15400
    yield "spring", second, field(2) + click(14300, 543, 211, hold=1600) + taps(16400, 58, 460, 425, 325), 43600

    # The two doors are reached by clicking one tile north from the road.
    shop = field(5) + taps(14300, 2, 435, 318, 300) + taps(15500, 3, 435, 318, 190)
    for gold in (999, 1000, 1001):
        purchase = shop + taps(17100, 3, 500, 315, 160) + sequence(19000, (165, 147), (180, 192), (335, 170))
        yield f"buy{gold}", village(first, 20, gold), purchase, 21161
    trade = field(5) + taps(14300, 2, 435, 318, 300) + click(15500, 318, 190)
    trade += select(16400, 83, 102) + select(17400, 185, 83) + select(18500, 165, 145)
    trade += select(19500, 160, 191) + select(20500, 538, 295)
    yield "sell", village(first, 20, 200), trade, 21195
    forge = field(5) + taps(14300, 2, 435, 222, 300) + taps(15500, 3, 435, 318, 190)
    for gold in (54, 55, 56):
        upgrade = forge + taps(17100, 3, 500, 315, 160) + select(19000, 75, 84) + select(20200, 94, 158)
        yield f"forge{gold}", village(first, 12, gold), upgrade, 20711

    rats = position(second)
    battle = field(5) + click(14300, 284, 199, hold=900)
    for i, name in enumerate(("arrow", "bomb", "mine")):
        action = sequence(17000, (158, 263), (315, 120), (260 + i * 40, 120), (320, 330))
        aim = (190, 262) if i == 2 else (418, 196)
        yield name, trained(rats), battle + action + click(20600, *aim) + select(21700, 340, 100), 22663
    for i, name in enumerate(("charge", "wait")):
        action = sequence(17000, (158, 199), (395 + i * 40, 120)) + select(19300, 320, 109)
        yield name, rats, battle + action, 20160
    use = battle + sequence(17000, (158, 199), (355, 120)) + select(18900, 184, 53)
    yield "potion", rats, use + select(20000, 472, 100) + select(21100, 159, 199), 22500
    rounds = battle.copy()
    for i in range(10):
        rounds += turn(17000 + i * 9100)
    yield "attrition", rats, rounds, 108000

    # Select the member's name to access experience, inventory and spells.
    # The marker to its left changes deployment instead.
    roster = command(0, 2)
    yield "deploy", second, roster + select(17400, 80, 81) + select(18500, 80, 105), 19218
    yield "swap", second, command(2, 2) + select(17400, 126, 104) + select(18600, 136, 132), 19011
    mage = roster + select(17400, 160, 105)
    yield "magic", second, mage + select(18500, 69, 98), 19122
    yield "priest", second, roster + select(17400, 160, 153) + select(18500, 69, 74), 19123
    yield "personal", second, (mage + select(18600, 71, 50) + select(20000, 184, 55)
                               + select(21100, 477, 98)), 22020
    spend = mage + select(18500, 69, 26)
    point = sequence(19300, (74, 96), (74, 96), (106, 173), (302, 200, 2))
    yield "invest", second, spend + point + select(23200, 330, 111), 24317
    yield "refund", second, spend + point + select(23200, 389, 111), 24317
    yield "limit", second, spend + taps(19300, 8, 800, 74, 96), 25602

    # Inventory consists of byte pairs (item ID, quantity) after the count.
    for code in (17, 18, 34, 35, 36, 37):
        inventory = rats.copy()
        inventory[0x144B:0x144D] = bytes((code, 1))
        if code == 36:
            inventory[0x32 + 0xDF + 49] = 0  # the mage is down
        yield f"item{code}", inventory, (use + select(20000, 472, 100) + select(21100, 159, 199)
                                          + select(22200, 340, 101)), 23541
    fallen = trained(rats)
    fallen[0x32 + 0xDF + 49:0x32 + 0xDF + 51] = b"\0\0"
    revive = battle + click(17000, 64, 198) + click(17700, 315, 120)
    revive += select(18900, 457, 124) + click(20100) + select(21400, 195, 117)
    revive += select(22700, 340, 100) + select(23700, 190, 198) + select(25000, 340, 100)
    yield "revive", fallen, revive, 26143

    yield "enemy", rats, battle + click(17000, 414, 202), 18290
    adjust = sequence(12000, (136, 42, 2), (174, 148), (121, 122), (99, 157), (463, 243))
    yield "edit", second, menu(2) + click(10900) + adjust, 21991
    reselect = battle + click(17000, 158, 199) + click(17700, 195, 120) + click(19200, 281, 196)
    yield "reselect", rats, reselect + select(20400, 412, 96) + click(21500, 240, 197, 2), 21992


def keyboard(t, *scans):
    for i, code in enumerate(scans):
        yield t + i * 660, "k", 0, 0, code
        yield t + i * 660 + 120, "k", 0, 0, code + 128


def keyboard_routes(slot):
    # After the startup prompt, IRQ1 supplies the game's key matrix.
    music = list(keyboard(9500, 72, 28, 80, 80, 57, 1))
    yield "keys", slot, title() + music, 14022
    editor = list(keyboard(12200, 77, 80, 28, 14, 1))
    yield "back", slot, menu(2) + click(10900) + editor, 16061
    yield "commands", slot, field(2) + list(keyboard(14000, 1, 80, 28)), 16062

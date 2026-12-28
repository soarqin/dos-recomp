"""New campaigns, extended AI turns and player-directed battles."""

from hashlib import sha256

from .commands import provinces
from .smoke import CENTER, clicks

YES = (590, 56)
MAXIMUM = (610, 225)
ACCEPT = (610, 250)
FIRST = [(330, 240), (330, 260), (330, 197)] + [CENTER] * 9
SECOND = [(330, 240), (330, 260), (330, 220)] + [CENTER] * 9


def repeat(start, count, point=CENTER, interval=500):
    return [(start + i * interval, *point) for i in range(count)]


def turns(start, count):
    # End orders, confirm, advance the battle reports and dialogue.
    for i in range(count):
        t = start + i * 4200
        yield t, 580, 250
        yield t + 1300, 580, 125
        yield t + 2300, 320, 240
        yield t + 3100, 320, 240


def campaigns():
    keys = [28, 80, 80] + [28] * 30
    keyboard = [(2000, 1)] + [(13000 + i * 700, key) for i, key in enumerate(keys)]
    yield "keyboard", keyboard, {14400: "e6bbcc7b415348124d53", 34500: "559c9f51ef456daadc3f"}

    # Two players choosing separate tribes and the first embassy.
    players = [CENTER] * 7 + [(320, 245)] * 3 + [(320, 213)] * 4
    players += [CENTER] * 7 + [(320, 230)] * 4 + [CENTER] * 11 + [(320, 230)] + [CENTER] * 20
    yield "two-players", clicks(players), {40900: "b57cffae180f3b50bc7e", 45000: "d7a4acde2e7009b50a2c"}

    # Computer play with battles hidden. A single campaign runs to the
    # unification message and returns to the 1184 country selector.
    computer = [CENTER] * 3 + [(320, 279)]
    fast = [(320, 250)] * 4 + [(320, 230)] + [CENTER] * 4
    actions = clicks(computer + fast) + repeat(22500, 3015)
    yield "unification", actions, {1440000: "0bd4370c35491d9af8ff", 1530000: "5be4be53f48f7f06d349"}

    # Show both the strategic and close-up battles in the same opening.
    watch = [CENTER] * 4 + [(320, 230)] + [CENTER] * 4
    actions = clicks(computer + watch) + repeat(22700, 970)
    yield "siege", actions, {315000: "d4a58924f625f6ebd2a1", 510000: "369ead83e8f168070b0e"}
    yield "opening", [], {230000: "87d378e74cd43a4f1158", 300000: "1661eb027f81c2efa5aa"}


def tactics(load):
    overwrite = [(590, 327), (590, 295), CENTER, (320, 170)] + [YES] * 2 + [CENTER] * 3
    yield "overwrite", clicks(load + overwrite), {25000: "83031410cde3fe6624b2", 29000: "d76a8e40fc56a2e61d5b"}

    # Attack country 2, send five units and let the game assign officers.
    attack = [(590, 154), (590, 68)] + [(520, 170)] * 3 + [(530, 195)] * 3
    command = [(590, 66)] * 2 + [(590, 99)] * 2
    supply = [(545, 202), (608, 250)] + [(590, 70)] * 2
    supply += [MAXIMUM, ACCEPT, CENTER, MAXIMUM, ACCEPT] + [(590, 70)] * 2
    battle = clicks(load + attack + command + supply + [CENTER] * 6)
    auto = battle + [(43500, 580, 159)] + repeat(45000, 4)
    yield "return-from-battle", auto + list(turns(48000, 40)), {173000: "3c37a28b964075cf9feb", 216000: "613786256f9d01b684a4"}

    # Place both armies by hand, then delegate or give a movement order.
    manual = battle + [
        (43000, 575, 127), (44400, 320, 124), (45100, 385, 124), (45800, 460, 124),
        (47000, 580, 123), (49000, 580, 123), (51000, 575, 125), (52000, 575, 125),
    ]
    orders = manual + [(54000, 580, 319), (55000, 580, 127)] + repeat(57000, 6)
    orders += [(61000, 580, 250), (62800, 580, 125)] + repeat(64500, 10)
    yield "delegate", orders, {64000: "a843d2aabeda4c44cd42", 72000: "fe728f19ca3507e66510"}
    move = manual + repeat(53500, 3, (575, 125)) + repeat(56500, 5, (350, 300))
    yield "march", move, {56500: "434a384ef28b3b81ee8b", 60000: "61445ae329c841948d4c"}

    end = clicks(load + [(590, 356)] + [YES] * 3)
    yield "other-war", end + repeat(25000, 150, (590, 100), 440), {48000: "97893c5fd6fbf9e9f5a1", 90000: "75746ed53d1442ec0128"}
    adjust = [(590, 195), (590, 65)] + [CENTER] * 3 + [(605, 69)] * 4 + [(460, 290)] * 2
    yield "allocation", clicks(load + adjust + [CENTER] * 3), {28700: "1fdd568fcf0ffb7f6319"}


def revisions(run):
    # These records are mutable. Only play the extra cases when the original
    # slots match, so a player's later saves cannot select a different route.
    scenario = (run / "SCENARIO.GK2").read_bytes()
    if sha256(scenario).hexdigest() == "79994d6c6561d996bafb9f8880af2eb025d3ee0c568bdeb2999ab48299501cf8":
        world = [CENTER, (320, 239), (310, 199), CENTER, (320, 279)]
        world += [(320, 250)] * 4 + [(320, 230)] + [CENTER] * 6
        yield "world-observer", clicks(world) + repeat(24500, 1200), {500000: "9ee937844776c33e932a", 640000: "1f268c02739b95ab1524"}
        # Select the ruler of country 16 and end his first turn.
        start = [CENTER, (320, 239), (310, 199)] + [CENTER] * 6 + [(313, 190)] * 2
        start += [CENTER] * 4 + [(320, 235)] * 5 + [CENTER] * 3 + [(320, 230)] * 3
        actions = clicks(start + [CENTER] * 12)
        actions += repeat(41500, 2, (590, 360)) + repeat(43000, 3, YES)
        actions += repeat(44900, 150, (590, 102))
        yield "world-ruler", actions, {56500: "8211b37c9110ececd7c6", 80000: "2caaee7eb6573c0f0b90"}
    else:
        print("Skipping the original world scenario (different SCENARIO.GK2)")

    data = (run / "SAVEDATA.GK2").read_bytes()
    first = "90c7f860d8c53f6abaa239509320d5a7431d3b896ffaf1454b4ea609ba4c8fd5"
    if data[1] and sha256(data[156:8236]).hexdigest() == first:
        yield from provinces(FIRST)
        actions = clicks(FIRST + [(590, 355)] + [YES] * 3)
        for i in range(99):
            t = 24400 + i * 1900
            actions += [(t, 590, 100), (t + 500, 450, 224), (t + 1000, 320, 220), (t + 1500, 480, 255)]
        yield "diplomacy", actions, {62000: "2ea18b52893acf6fee5e", 210000: "edbcece3991c49e77fd9"}

        army = [(590, 165), (590, 70)] + [CENTER] * 2 + [(530, 196)] * 4 + [YES] * 6
        actions = clicks(FIRST + army) + repeat(30600, 8, (585, 68))
        actions += repeat(35600, 4, MAXIMUM) + repeat(38200, 4, ACCEPT) + repeat(41000, 6, (590, 66))
        yield "recruit", actions, {40000: "59eadd22ecc6c27556fa", 45500: "ca9a184261f0e0c5f55b"}
    else:
        print("Skipping the original 1195 slot")

    second = "85ca2ed92a3e9345e318e385c6a804862d6484e5fcb8cb673116a07ae67b52e9"
    if data[2] and sha256(data[8236:16316]).hexdigest() == second:
        attack = [(590, 164), (590, 70)] + [CENTER] * 2 + [(370, 155)] * 3 + [YES] * 2
        actions = clicks(SECOND + attack + [(590, 100)] * 2)
        actions += repeat(30000, 3, MAXIMUM) + repeat(32000, 3, ACCEPT)
        actions += repeat(34400, 2, YES) + repeat(36200, 2, MAXIMUM) + repeat(37800, 2, ACCEPT)
        actions += repeat(39500, 2, MAXIMUM) + repeat(41000, 2, ACCEPT) + repeat(42600, 4, YES)
        actions += repeat(45400, 6) + repeat(50500, 4, (580, 160))
        yield "world-attack", actions + list(turns(55000, 36)), {90000: "a1c9818ad2a36e953d39", 150000: "9fd6b2e4857faa380f2f"}
        winter = clicks(SECOND + [(590, 356)] + [YES] * 3) + repeat(24500, 162, (590, 100), 440)
        yield "world-winter", winter, {51000: "4fa8cc03e3aa3e93c1bb", 100000: "08d08d0c20c3cb9ad471"}
    else:
        print("Skipping the original 1196 slot")

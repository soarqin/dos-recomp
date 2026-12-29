"""Menu-loaded encounter saves and normal launches of the Chinese game."""

import re
import struct

from common.replay import directory
from ..generate import package_assets
from . import smoke
from .smoke import CAMP, FOREST, OPTIONS, PARTY, TITLE, play

# Level, open tile, facing, frame after stepping, turning and using the weapon.
LEVELS = (
    (1, 500, 0, "8300ca40fb195f8a"),
    (2, 500, 0, "1d7c30d571705194"),
    (3, 499, 3, "b88cb19f2e025d0e"),
    (4, 498, 0, "fe73715126baea54"),
    (5, 498, 3, "5740129907380636"),
    (6, 498, 3, "60e0f126914864df"),
    (7, 493, 2, "fcd934025a410416"),
    (8, 500, 1, "7e1b808251f57d35"),
    (9, 498, 0, "3f1cbe3332d71d5b"),
    (10, 504, 0, "f8850cb5f8f18f80"),
    (11, 500, 2, "82335cda4b846b92"),
    (12, 499, 3, "aee76a85f667a446"),
    (13, 500, 0, "d7c93177af18ad93"),
    (14, 499, 3, "aee76a85f667a446"),
    (15, 503, 0, "fdd69dd69c7647da"),
    (16, 497, 3, "26d500bf5eda047d"),
)

# Entry level, tile, facing, destination level and expected result.
ENCOUNTERS = (
    (1, 270, 3, 1, "ed78fd2ffc3aed2b"),   # Closed door
    (1, 56, 3, 1, "118c212c6fbf9bb2"),    # Stairs up
    (1, 58, 1, 2, "04819e6328e7a35e"),    # Stairs down
    (1, 68, 1, 1, "196b30f5cca60d29"),    # Barrel
    (4, 337, 3, 5, "51acba080c808263"),   # Priests
    (4, 497, 2, 1, "f46c7eb6522ac826"),   # Catacombs
    (4, 176, 2, 4, "6d34d4f365d34d46"),   # Skulls
    (5, 75, 1, 5, "e242b189753e8457"),    # Portal
    (5, 302, 1, 4, "612fa1ed80335989"),   # Back to the forest
    (15, 84, 1, 15, "0dc0bbeeccaef5f7"),  # Crimson tower
    (16, 144, 2, 16, "43299259d5abce17"), # Serpent attack
)


def create_party():
    actions = TITLE + ((5500, 130, 95),)
    for n, letter in enumerate((30, 48, 46, 32)):
        t = 6500 + n * 5500
        actions += ((t, 24 + 64 * (n % 2), 79 + 64 * (n // 2)),
                    (t+800, 28), (t+1450, 28), (t+2100, 28), (t+2750, 28),
                    (t+3500, 200, 87), (t+4300, letter), (t+4600, 28))
    return actions + ((29400, 65, 189), (31700, 28), (33500, 28))


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "campaign-")
    package_assets(game, run)
    slot = run / "EOBDATA0.SAV"
    original = slot.read_bytes()
    scratch = run / "LEVELS.TMP"
    levels = scratch.read_bytes()

    def case(actions, frames, position=None, health=(), *, prepared=None, floor=0):
        data = bytearray(original if prepared is None else prepared)
        if position:
            level, tile, facing = position
            struct.pack_into("<4H", data, PARTY, level, floor, tile, facing)
        for i, hp in enumerate(health):
            struct.pack_into("<h", data, 20 + i * 345 + 27, hp)
        slot.write_bytes(data)
        scratch.write_bytes(levels)
        trace = play(exe, run, actions, frames)
        if position:
            assert f"rb LEVEL{level}.INF " in trace
        return trace

    intro = case((), {14000: "b25731a972640bf9", 60000: "7d163ec7c056c0f6",
                      96000: "ef40f6f2057a69e6", 148000: "6dccc15ac3288536",
                      200000: "8f5db16e4f348254"})
    check_voice(intro, "EOB")
    trace = case(TITLE + ((5500, 155, 109), (6700, 270, 111), (8100, 116, 140), (8900,)),
                 {6400: "d59b65de827e9620", 7700: "955b5a91bd5d4c51"})
    assert "exit 4c00" in trace
    case(create_party(), {28000: "4e6eccdf1782d5be", 32900: "d0299950f587a03c",
                          36000: "6a73f6e7802425e9"})

    for level, tile, facing, digest in LEVELS:
        case(FOREST + ((8950, 33, 134), (10400, 15, 135), (11200, 195, 51, 2)),
             {12100: digest}, (level, tile, facing))

    approach = FOREST + ((8900, 88, 61), (9650, 33, 134), (10500, 88, 61),
                         (11700, 28), (12500, 33, 134), (13800, 28), (14900, 33, 134))
    for level, tile, facing, destination, digest in ENCOUNTERS:
        trace = case(approach, {16200: digest}, (level, tile, facing))
        assert f"rb LEVEL{destination}.INF " in trace

    # The wolf closes in during the first two moves. Alternate the front weapons.
    attacks = tuple((10500 + 510*i, 230 + 72*(i % 2), 24, 2) for i in range(40))
    case(FOREST + ((8700, 33, 135), (9400, 33, 135)) + attacks,
         {16000: "f08c173e9ed587d5", 48000: "aa2cbb7f4d6340c3"})
    case(FOREST + ((8650, 33, 134), (9400, 305, 187), (10100, 28), (11400, 28),
                   (12700, 34, 135), (13600, 238, 24, 2), (14300, 307, 24, 2), (15000, 231, 39, 2)),
         {9900: "bb701101c8d6ac8b", 10700: "d27e6d7b6398aaab", 15500: "0a3e6cb968ce1384"})
    # Move rations to the food slot, switch characters, inspect stats and drop a weapon.
    case(FOREST + ((8700, 198, 27, 2), (9450, 190, 46), (10100, 249, 45),
                   (10800, 307, 41), (11600, 309, 154), (12600, 309, 154),
                   (13700, 231, 122), (14600, 80, 95), (15400, 78, 94)),
         {12100: "d3166f104f16080b", 16000: "9339769517c18243"})
    case(CAMP + ((9400, 80, 93), (10200, 70, 16), (10900, 70, 33),
                 (11600, 70, 53), (12300, 70, 73)), {12900: "e1dbd544c0f9a1b3"})
    case(OPTIONS + ((10300, 55, 29), (11200, 73, 27), (12000, 35, 65)),
         {15400: "ee4d457718a4161c"})
    case(OPTIONS + ((10200, 87, 68), (11200, 206, 26)), {10900: "5f3d6a340f4fa7f1"})
    # Scribe a scroll, prepare priest and mage spells, rest in two locations.
    case(CAMP + ((9400, 80, 73), (10100, 62, 33), (10800, 28), (11500, 30, 31),
                 (12400, 28)), {9900: "ea76ef29cd678979", 12000: "86bd32274ea66906"})
    case(CAMP + ((9400, 80, 53), (10100, 276, 86), (11100, 43, 66), (11800, 152, 133)),
         {11600: "8393e1a5bce545fb"})
    case(FOREST + ((8900, 304, 186), (9700, 75, 33), (10400, 35, 66), (11100, 35, 66),
                   (11800, 40, 95), (12500, 148, 133), (13400, 85, 12), (14500, 30, 65)),
         {14000: "abb337db8e0b8ac7", 24000: "bce090395db80e21"}, (1, 500, 0))
    case(CAMP + ((9400, 100, 13), (10600, 34, 66), (11900, 28), (13300, 28)),
         {9900: "e63d12e329abaaa1", 16700: "c329ba88ec9a44fb"}, health=(2,))
    trace = case(FOREST + ((9300, 146, 95), (10600, 28)),
                 {8800: "d93c560c35652381"}, health=(-10,) * 4)
    assert "exit 4c00" in trace
    more_actions(case, original, approach)
    spells(case, original)
    ending(case, run)
    slot.write_bytes(original)
    for device in (0, 2):
        scratch.write_bytes(levels)
        (run / "EOSPREFS.DAT").write_bytes(struct.pack("<3H", 3, device, 1))
        trace = play(exe, run, FOREST + ((8800, 33, 134), (9700, 230, 26, 2)),
                     {11200: "dda128509c03e1e6"}, adlib=False)
        assert ("rb FOREST.SND " in trace) == (device == 2)


def check_voice(trace, stem):
    assert all(f"rb {stem}{i}.VOC " in trace for i in range(1, 21))
    # Ignore the single-byte IRQ probe and count actual DMA transfers.
    assert len(re.findall(r"^PCM [0-9a-f]+ \d{4,}$", trace, re.M)) >= 20


def more_actions(case, original, approach):
    # Reroll and edit stats, accept and name the fighter, then remove him.
    case(TITLE + ((5500, 130, 95), (6500, 21, 77), (7300, 28), (7950, 28),
                  (8600, 28), (9250, 28), (10000, 160, 74), (10800, 201, 73),
                  (11500, 72), (12100, 77), (12900, 80), (13700, 75), (14400, 28),
                  (15500, 198, 72), (16200, 207, 88), (17000, 30), (17400, 28),
                  (18500, 30, 79), (19300, 154, 74), (20100, 28)),
         {16900: "ff10b35dab34d05b", 19100: "934b1199fe8dcedc", 20900: "1fe8c0a27b55503a"})
    case(FOREST + ((9000, 140, 58), (9900, 125, 50), (10700, 140, 68),
                   (11600, 88, 50), (12500, 32, 132), (13400, 33, 132)),
         {14100: "b51d64230cae2a94"}, (1, 270, 3))
    case(approach + tuple((t, 28) for t in range(17000, 34000, 1300)),
         {18800: "f3ea286289055f44", 25100: "146c4fa96c3ddacb"}, (4, 337, 3))
    case(FOREST + ((8650, 199, 28, 2), (9420, 190, 46), (10000, 87, 64),
                   (10700, 80, 81), (11300, 202, 62), (11900, 230, 124),
                   (12600, 199, 20), (13500, 234, 21, 2), (14100, 197, 15)),
         {10400: "b9f282c1926ed9eb", 13900: "4a008a2c4f404f41"})

    # Dismissal requires more than the four initial characters. Give the
    # extra members unique IDs and names, with no shared equipment.
    party = bytearray(original)
    for i in (4, 5):
        dst = 20 + 345 * i
        src = dst - 4 * 345
        party[dst:dst+345] = original[src:src+345]
        party[dst] = i
        party[dst+2:dst+13] = bytes([65 + i]) + bytes(10)
        party[dst+221:dst+275] = bytes(54)
    case(OPTIONS + ((10100, 77, 69), (11200, 199, 134), (12000, 30, 66), (12900, 28)),
         {10800: "738f4873a0168119", 11800: "f885ba8fa9cc2d5d"}, prepared=party)

    party = bytearray(original)
    for i in range(4):
        hero = 20 + 345 * i
        party[hero + 37] = 0  # No food
    party[20 + 345 + 1] |= 2  # Poison
    case(CAMP + ((9400, 75, 10), (10300, 33, 65), (11500, 32, 66), (12900, 32, 66),
                 (14000, 34, 66), (15000, 28), (17000, 28)),
         {10800: "e5985b6b26b91714", 23500: "9b0f986f1fb9c6a6"},
         (1, 500, 0), health=(2,) * 4, prepared=party)


def spells(case, original):
    # Spell ID, book page and frame just after casting. The mage and cleric
    # have separate learned spell lists and different right-hand equipment.
    mage = (
        (1, 1, "7dc3ea05c9c516c2"), (2, 1, "1d354c8608ceb5e7"),
        (3, 1, "dcb6f131ad0ac145"), (4, 1, "eb533d0a27608c0a"),
        (5, 1, "87b951473a0c6b14"), (8, 2, "7f2a3423fe70f831"),
        (11, 2, "9964d6fa0a3710ff"), (12, 3, "fa4a41781ea6cba4"),
        (13, 3, "357fd5c9558fa5fb"), (14, 3, "9e6eba06ed0b7b98"),
        (16, 3, "8df86cb8db1a9e07"), (18, 3, "52a3cb222882a01f"),
        (20, 4, "dc053c8cdf111aae"),
    )
    priest = (
        (1, 1, "05e18e0004df0230"), (2, 1, "7343d91fb49d0a9f"),
        (3, 1, "32049481addc3971"), (5, 1, "07c3b59d8fe72fe2"),
        (6, 2, "a64f3fd84b6eab2b"), (8, 2, "7a5ec1f1ffc2fbc3"),
        (10, 3, "23976232e19a7335"), (14, 3, "eb580500796245e8"),
        (16, 4, "30fe1e06c9fea50f"), (17, 4, "eeb6ae1b71754afd"),
        (18, 4, "9d651bb0328c7a06"),
    )
    for member, hand_x, offset, other, book in ((2, 231, 57, 1, mage), (3, 302, 137, 5, priest)):
        for spell, page, digest in book:
            data = bytearray(original)
            hero = 20 + 345 * member
            inventory = hero + 221
            slots = list(struct.unpack_from("<8H", data, inventory))
            slots[0], slots[other] = slots[other], slots[0]
            if member == 2:
                slots[1], slots[7] = slots[7], slots[1]  # Empty hand for touch spells
                known = struct.unpack_from("<I", data, hero + 217)[0]
                struct.pack_into("<I", data, hero + 217, known | (1 << (spell - 1)))
            struct.pack_into("<8H", data, inventory, *slots)
            data[hero + offset + 10 * (page - 1)] = spell
            case(FOREST + ((8750, hand_x, 79, 2), (9390, 76 + 18 * (page - 1), 124),
                           (10000, 93, 136), (10900, 193, 26), (11900, 33, 136),
                           (12800, 33, 135), (13600, 230, 24, 2)),
                 {10500: digest}, prepared=data)


def ending(case, run):
    # Let the game serialize its level 16 map before preparing either fight.
    case(smoke.SAVE, {13000: "ad6920c003f9cf75"}, (16, 497, 3), floor=1)
    saved = (run / "EOBDATA1.SAV").read_bytes()
    assert struct.unpack_from("<4H", saved, PARTY) == (16, 1, 497, 3)
    attack = FOREST + ((8880, 230, 24, 2), (10000, 302, 24, 2),
                       (11600, 276, 191), (12800, 238, 24, 2))
    for phase in (0, 1):
        data = bytearray(saved)
        for member in range(2):
            sword = struct.unpack_from("<H", data, 20 + 345 * member + 221)[0]
            data[2182 + sword * 14 + 13] = 3
        # One hit point left in the current form, one square west of the party.
        actor = 10582 + 15 * 2130 + 1230
        struct.pack_into("<BBH5B", data, actor, phase, 0, 496, 4, 1, 0, phase, 4)
        struct.pack_into("<HH", data, actor + 12, 150, 1)
        data[actor + 22] = 0x40
        if not phase:
            case(attack, {11000: "732b8f642601f3cb", 14500: "7e06c384ac4e911a",
                          20000: "6abbc44853420238"}, prepared=data)
            continue
        trace = case(attack + ((183000, 1), (190000,)), {
            8700: "646e2b8c870a10c1", 32000: "79a55893e8239404",
            115000: "9915231d193578bd", 150000: "6fbbda551e707b4d",
            180000: "81739519334273f3",
        }, prepared=data)
        check_voice(trace, "EOBF")
        assert "exit 4c00" in trace and "wb+ FINAL.SAV" in trace
        assert (run / "FINAL.SAV").stat().st_size == len(saved)

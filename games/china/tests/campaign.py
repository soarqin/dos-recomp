"""Menu-driven campaigns from original saves. All offsets are for China 2.0."""

from struct import pack_into

from common import replay
from .smoke import click, frame, history, key


def load(slot=0):
    return key(350) + click(780, 315, 264) + click(1030, 311, 196 + slot * 22)


def settle():
    return load() + click(1450, 300, 300) + click(1630, 342, 218) + click(1830, 395, 140)


def clicks(*points):
    return "".join(click(*point) for point in points)


def spaces(start, count, interval):
    return "".join(key(start + i * interval, 57) for i in range(count))


def play(exe, run, events, tick, digest):
    (run / f"frame{tick}.bmp").unlink(missing_ok=True)
    trace = replay.replay(exe, run, events + f"{tick} f\n{tick + 15} q\n", timeout=480)
    if f"exit 0 tick {tick + 15}" not in trace:
        raise AssertionError(trace)
    frame(run, tick, digest)


def city(exe, run):
    # Budget deficit, resources, construction, city census and self-rule.
    play(exe, run, settle() + clicks((2080, 100, 102), (2240, 239, 170), (2380, 268, 192),
                                    (2520, 311, 212), (2660, 276, 236)),
         2730, "ddbdcabb22ae3f06054e79ea01fff141bc505b4879b6d98cb1e7e7d30ae6a3c2")
    play(exe, run, settle() + click(2080, 110, 200),
         2200, "7401b10143d31556311cdc4516d1bfad679d16d0aca69d4b260634fe14f105ab")
    world = settle() + click(2100, 110, 325)
    play(exe, run, world + click(2400, 128, 12) + click(2610, 131, 39),
         2770, "a8df0d2ebea74d0d8c368232cb6b9150a4099fa48c259c8dcbb1532079768b80")
    play(exe, run, world + click(2320, 130, 12) + click(2480, 135, 64) + spaces(2670, 110, 54),
         8780, "9d7afb9ce9e984168ba2c942af088a60cf84915cc8bd78c6e0705550c7ab2e66")


def starts(exe, run):
    # Random map, Emperor difficulty, Yan Di. Then enter two custom names.
    random_map = key(350) + click(780, 315, 242)
    play(exe, run, random_map + click(920, 315, 210) + click(1050, 310, 206) + key(1250) + key(1420),
         1700, "3d90ae6e76aad71ba3d4cedda40f568ea75d773ea775094c37d85787b8bfec7a")
    play(exe, run, random_map + clicks((920, 315, 232), (1050, 310, 160), (1230, 190, 183),
                                      (1380, 215, 183), (1530, 395, 142), (1680, 151, 184),
                                      (1830, 133, 181), (1960, 395, 142)),
         2170, "903c8e687d6e5689c5fde49e6b541f5f966eeb77ea3333b40ac35c1b58eae1a3")
    play(exe, run, load() + key(1520, 72) + key(1630, 77) + key(1760, 75) + key(1880, 80),
         1940, "291108de9bd4560b2c63be5fdc0f93d903d56e57f761e6ec4c52dc0712faf407")
    play(exe, run, load() + clicks((1420, 192, 12), (1590, 190, 39), (1760, 415, 412, 2),
                                  (1960, 255, 12)),
         2080, "0aa481d58012e06b88a1ea381d3f2031fd09a5bb706e2437f4d84f42c863ca6d")
    play(exe, run, load() + click(1510, 322, 11) + click(1720, 324, 37),
         1850, "6dad1b22e34ea10fc9b0bea9686abc817014953ee7a47b6ca75349aebb333898")


# 43AF58h writes the two maps, visibility cache, rulers and 11 countries.
# With no cities yet, country one's first 17-byte unit is at 317935.
MAP = 19 + 0x4740
COUNTRIES = MAP + 0x42CC0 + 0x4744 + 0x13C4
PLAYER = COUNTRIES + 252
RECORDS = COUNTRIES + 11 * 252
UNIT = RECORDS
YAN_CITY = UNIT + 34


def tile(x, y):
    return MAP + (152 * y + x) * 15


def encounter(saved, kind, *, field=False, garrison=False):
    data = bytearray(saved)
    if data[UNIT + 8:UNIT + 10] != bytes((91, 45)) or data[YAN_CITY + 11:YAN_CITY + 13] != bytes((95, 29)):
        raise AssertionError("Unexpected unit or city order")
    # Move west of Yan Di's field unit or capital. Keep the unit list,
    # map references, view origin, discovered squares and totals together.
    x, y = (92, 27) if field else (94, 29)
    pack_into("<HH", data, 10, x - 11, y - 11)
    data[UNIT] = kind
    data[UNIT + 8:UNIT + 10] = bytes((x, y))
    pack_into("<H", data, PLAYER + 34, 1)
    if kind in (13, 14):
        pack_into("<H", data, PLAYER + 36 + 2 * (kind - 13), 1)
    old, new = tile(91, 45), tile(x, y)
    data[new + 7:new + 11] = data[old + 7:old + 11]
    data[old + 7:old + 11] = bytes(4)
    for at in (new, new + 15):
        data[at + 5] |= 2
    if garrison:
        data[YAN_CITY + 21] = 1
        data[YAN_CITY + 117 + 8:YAN_CITY + 117 + 10] = bytes((95, 29))
        at = tile(93, 27)
        data[at + 3] = 0
        data[at + 7:at + 11] = bytes(4)
    return data


def frontier(exe, run, saved):
    slot = run / "SAVE/SAVE-0.DAT"
    east = load() + key(1530, 77)
    village = bytearray(saved)
    village[tile(92, 45) + 4] = 1
    slot.write_bytes(village)
    play(exe, run, east + key(1710), 1950, "7f0e61c40bbadc2b0cce1406357accadddfa01ddeadcd7dd630d6cc7ed5191b8")
    slot.write_bytes(encounter(saved, 14))
    play(exe, run, east + click(1810, 380, 335), 1880, "0f72d23d0e6dad4381fd2a83ea535385a881a52129ea2e5ae4dfba00ab78447c")
    slot.write_bytes(encounter(saved, 12, field=True))
    play(exe, run, east + key(1800) + key(2020) + key(2240) + key(2500, 57),
         2690, "633b3a55cc1b548f4320499b655315e3b06a3f0c02ff5ed172e9ab18e6d74f26")
    slot.write_bytes(encounter(saved, 1))
    play(exe, run, east + key(1760) + key(1950, 57) + click(2240, 106, 326) + key(2490),
         2700, "89e24ac0564f32a76f55465128f40c6721f0aa8c4a786f24df0d092506920ea4")
    slot.write_bytes(encounter(saved, 12, garrison=True))
    play(exe, run, east + key(1870) + key(2070) + key(2250, 57),
         2420, "435c4b8b30c06888013b9bc25b8564e53ef0fe21fb682e0cf5dfbf79d371e557")
    slot.write_bytes(encounter(saved, 13, field=True))
    play(exe, run, east + click(1840, 385, 279), 1990, "5188225ade1098e8343bc21ced4d322d8826801d7d36a8862038cd6b42fb306a")
    slot.write_bytes(saved)


def diplomacy(exe, run, saved):
    slot = run / "SAVE/SAVE-0.DAT"
    east = load() + key(1530, 77)
    slot.write_bytes(encounter(saved, 13, garrison=True))
    # Intelligence, sabotage, technology theft, propaganda, purchase and intrigue.
    for row, digest in enumerate((
        "e7441e646470fe77f5115aa04cfa4f2d33f57536bb881c76c3cdd951ca807212",
        "2e57eeec24d6f45997719446e9f79040f6631f86ddfe59372f26ee6f4f25f069",
        "2863ffeb58e71a60b8d7f311602faa58ed1896b5af0e60ed3027d63efe491204",
        "0d4a91ab1ec589214e4ef7f23d3b77fc2d73a071f727b17d98576a0897e298ef",
        "a3ffc767f8c4164a4eaafa48997c4bd3fe0fa4b6e192bfb5fa8a6747429a3b19",
        "a3ffc767f8c4164a4eaafa48997c4bd3fe0fa4b6e192bfb5fa8a6747429a3b19",
    ), 1):
        play(exe, run, east + click(1810, 390, 220 + row * 21), 2140, digest)
    audience = east + click(1810, 390, 220)
    for row, digest in enumerate((
        "155f74a4de62d29ac9edaa509b3583272063ac56ff23f6e927300de4a69b02ac",
        "e2f6585701a8f879f601b014de461db3123af4b8d1c0d3b68872f73784b500b7",
        "15c72adb638399ecd50e5a62081ea9c4db38b6ad7b6992aeaaa9b7d529d0fcd6",
        "6abda1e0a0ce04db8a33eba027de5f070fdb8b785deaae3a6d3b2cb1b05abff6",
        "94d49a0d6aa16b2cf2e4a3436eb3816cbeb38d92b678feec94f499ae1e75f846",
        "bd8e3d94ecb8a64755b43a3873a7822378a75fb8a443e4f679ee0a550d92c37f",
        "bd8e3d94ecb8a64755b43a3873a7822378a75fb8a443e4f679ee0a550d92c37f",
        "02bd0b8214b5c76c6d06869f0c62da1e0c98c54cd0ace091933473468e59e57f",
        "02958c8998c7fb46b76401207b98fd9d8155470175270ae3e20cc0031d9c1899",
    )):
        events = audience + click(2030, 390, 220 + row * 21) + key(2370) + key(2550) + key(2780)
        play(exe, run, events, 2950, digest)
    slot.write_bytes(saved)


def ending(exe, run, saved, index):
    slot, catalog = run / "SAVE/SAVE-0.DAT", run / "SAVE/SAVE.DAT"
    data, listing = bytearray(saved), bytearray(index)
    pack_into("<h", data, 1, 1910)
    pack_into("<h", listing, 22, 1910)
    slot.write_bytes(data)
    catalog.write_bytes(listing)
    events = load() + spaces(1500, 33, 110) + "5180 f\n"
    play(exe, run, events + click(5300, 130, 268) + key(5560, 57),
         5840, "b25a3e2977dc633f687edd2ac6a06c86f0bf13bdfe7c562ad39a0a621ac800f6")
    trace = replay.replay(exe, run, events + click(5300, 507, 268) + "5800 q\n")
    if "exit 0 tick 5367" not in trace:
        raise AssertionError(trace)
    frame(run, 5180, "80d005cf4f0fa4b08077550837f1d2ebdf718a60b6711ec47efae4d85f5fc8bd")
    slot.write_bytes(saved)
    catalog.write_bytes(index)


def demonstration(exe, run):
    # The original Options > Demonstration switch hands the empire to the AI.
    normal = load() + clicks((1470, 390, 12), (1650, 402, 136), (1820, 466, 120)) + key(2010, 57)
    play(exe, run, normal + "5000 f\n9500 f\n", 70000, "b51efa8a5eb23ffbf2eea6ca9000c1b01bf7abb04cd2ae8034259e463bfbe2bf")
    frame(run, 9500, "3e53bd423821179407f778a803c0dd6dd6595721df5f8e3150535a2eb1717771")
    frame(run, 5000, "515f8ae0ecf10260fdc224c116aaf33ab89e964e915e4afa38e29961cb7cb916")


def emperor(exe, run):
    hard = history(0) + clicks((1680, 390, 12), (1850, 402, 136), (2020, 466, 120)) + key(2210, 57)
    play(exe, run, hard, 16800, "80ad41ce20d2a40b429072dc043c6fd4971e8d0509f27bf43f780756cfe4c46c")


def thresholds(exe, run, saved):
    slot = run / "SAVE/SAVE-0.DAT"
    # One warrior costs 60 in the city editor, one bribe costs 120.
    for gold, digest in enumerate((
        "e6d92c607e4bec064d70ff63662b060a36dbd37bed8e5e162f030fcfc62d32dc",
        "5e0c4a463aa6892dcea329d32188af656755263d7bb16f4a3a5f06e40e6deb38",
        "971864314be6ddac6fcb37b68fc2346782b6da551d1b4201de2d1ec9c3277080",
    ), 59):
        data = bytearray(saved)
        pack_into("<I", data, PLAYER + 40, gold)
        slot.write_bytes(data)
        play(exe, run, settle() + clicks((2080, 103, 165), (2260, 195, 97),
                                         (2470, 306, 259), (2680, 310, 350)), 2840, digest)
    for gold, digest in enumerate((
        "6a3570fcaaed63c90176c301a1e12b289a5d0f0335b3772e5e30e912bb9e4753",
        "8339c0dd8a7cc0bf99a1cbf3f458ac240bd01e4d143f4a6dc36d9570241e5505",
        "374cf774e89208baaf6fc1d319c1b18f28dbc2641435990fb92ae821b19581c4",
    ), 119):
        data = encounter(saved, 13, field=True)
        pack_into("<I", data, PLAYER + 40, gold)
        slot.write_bytes(data)
        play(exe, run, load() + key(1530, 77) + click(1840, 385, 279) + key(2050), 2250, digest)
    data = bytearray(saved)
    data[PLAYER + 49] = 1
    slot.write_bytes(data)
    play(exe, run, settle() + click(2100, 110, 325) + spaces(2300, 9, 100),
         3410, "d6533d9f4986b3e2eeb9ad061c5935fce59380f328dee22e74c84d4da18916c0")
    slot.write_bytes(saved)


def second_city_save(exe, run):
    events = settle() + clicks((2100, 110, 325), (2330, 60, 12), (2480, 70, 38), (2660, 311, 218))
    play(exe, run, events, 2900, "1fd450903741a21f25c684d531331054f21642f298f2418f4259024759b81597")
    slot = run / "SAVE/SAVE-1.DAT"
    saved = slot.read_bytes()
    if len(saved) != 337647 or saved[RECORDS:RECORDS + 4] != "有熊".encode("big5"):
        raise AssertionError("Expected the new city ahead of the remaining settler")
    play(exe, run, load(1) + clicks((1520, 305, 305), (1710, 103, 168), (1890, 330, 150)),
         2020, "31841c9d9bdf2794c8969bdb2106ce0a94d48f952277e310a6f5179998f4524b")
    # The first city now occupies the start of the variable-length records.
    data = bytearray(saved)
    pack_into("<f", data, RECORDS + 16, 0.0625)
    data[RECORDS + 72:RECORDS + 74] = bytes((1, 1))
    slot.write_bytes(data)
    play(exe, run, load(1) + spaces(1480, 13, 105), 2810, "ef4845db4e06ad651e1892e14443efd7c94f793249545f3cbc4d20154b6e2194")
    slot.write_bytes(saved)


def panels(exe, run):
    play(exe, run, load() + click(1470, 10, 8), 1560, "17e33bbf0b0b3df756f7717482f5eea2311d01e25808b1af1d3ca18e5dc1a81c")
    play(exe, run, settle() + click(2080, 104, 289), 2270, "06cd1328ed579603ece92213ddf2f055433501c876024c4125216cc830ac439e")
    play(exe, run, settle() + click(2070, 101, 231), 2200, "12dca7b5ab17fe07ed690ac81d8dd4221cfce0b5fb47e62c153790bf9e7901e0")
    play(exe, run, settle() + clicks((2080, 100, 102), (2240, 239, 170), (2380, 268, 192),
                                    (2520, 311, 212), (2660, 276, 236), (2780, 410, 401),
                                    (2920, 100, 137)), 3070, "da8be1a249a2e32c8dee918fac71bbaf4227c941242e8fe2ce6831eb3746d612")
    play(exe, run, key(350) + clicks((780, 315, 220), (920, 315, 252), (1050, 310, 226))
         + key(1250) + key(1420) + key(1640, 57) + key(1810, 57),
         1970, "ddba62154c1f9f8d70a5c7e15bb0e231f1d8ba07f9515ca6a366bd401b99e21c")


def commands(exe, run):
    play(exe, run, load() + clicks((1510, 322, 11), (1720, 324, 62), (1970, 145, 146),
                                  (2190, 321, 12), (2390, 329, 88)), 2510, "c76fd34f56ef28ee1a2b530e01b50c14c8f122438e7fbd6daa71c91ee6274bf2")
    play(exe, run, load() + clicks((1510, 322, 11), (1720, 324, 86), (1940, 160, 119),
                                  (2160, 321, 13), (2360, 324, 63)), 2470, "0c6ded5095edce4af9eb218721fb5c3698973bf1390f1648302ca89142f2544d")
    play(exe, run, load() + clicks((1460, 382, 12), (1640, 383, 37), (1810, 467, 54),
                                  (1990, 382, 12), (2190, 389, 60), (2390, 469, 73),
                                  (2580, 381, 13), (2790, 381, 109), (3000, 465, 119)),
         3170, "a9a85c17b950223e86c87fd9864d22c3c4d14f4440d242f4360e9ddcdfd99b0e")
    play(exe, run, load() + click(1490, 300, 298, 2) + click(1680, 258, 250, 2)
         + key(1910, 1) + key(2070, 59), 2210, "a3f8e28bbb992925cf9146f7c6c884f151b2247c973cb79af4c9f389ac58cdc4")
    play(exe, run, settle() + click(2080, 104, 266), 3200, "9cb61ed86c840da89511bf4c30fa3118f1fc5b5d8759d4c9003ab61db9272455")
    unit = load() + click(1450, 300, 300)
    play(exe, run, unit + key(1570, 80) + key(1640) + click(1870, 380, 292),
         2110, "35e363c1017eb88a724241bc370bdd70175c41a41cdae816bbcb1b4081b29b5e")
    # Walk down the unit order menu, including greyed-out orders.
    for row, digest in (
        (2, "4b4a0dc40572eac58b6713f413de0152529025ddfa70e5518c02cec4acd55dc5"),
        (3, "ca6c04b79e7008bb4e12f1b4bfc235dd9add5c71ff74a7ef4d2707f364925b06"),
        (4, "5d032be6bff9e7c7ef2324e522843e3802eb15b4088d5986d5256a5219739446"),
        (5, "f59b19aa5e6797da23e15447cd5faf9909de78e9d7c1a03cde71229443fdddf5"),
        (6, "bb5efdf479bef32cd3e3f3933d68745b5eebf6a80703197a9de0acc9d7574fb4"),
        (8, "fbd0dce8c1b90eb24b8faeb2990dbb7c654dda282b7ac0ac0f14506ac1f6e51f"),
        (9, "2b00ac4544e5c44e3359eae8b4a0de584fcdea49cd169395e8f1e2d2b1ebc086"),
    ):
        down = "".join(key(1560 + n * 32, 80) for n in range(row))
        play(exe, run, unit + down + key(1900), 2090, digest)

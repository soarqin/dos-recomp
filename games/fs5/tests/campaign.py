"""Replay prepared positions through the ordinary title and load screens."""

import struct
from concurrent.futures import ThreadPoolExecutor

from common.replay import directory
from ..generate import package_assets
from .smoke import EXIT, FIELD, SAVE, click, clicks, load, play
from .stages import duel, prepare


def attack(y):
    return load(15) + FIELD + clicks((23000, 315, 202), (24500, 477, y), (26200, 317, 168))


ATTACK = attack(268)

# Check both the encounter and its aftermath, including scripted interruptions.
FRAMES = {
    2: ("6e6bfac21842d26e", "2d459d1d17751d66"),
    3: ("eb4d2ac3ed79fdc1", "9bd6f77e24349f8f"),
    4: ("bde51b4fdd20ed79", "212d5aae07b2f852"),
    5: ("8737909d7d08f060", "fa05a8f10cfeb262"),
    6: ("34acc32ef043b2e4", "2979732dc4d03736"),
    7: ("8dc0574392fa3a72", "91df2bcc67caa26e"),
    8: ("7b22fc95593b15e6", "e6fd04024ae3a564"),
    9: ("58672429664eac3d", "c63c9027689709b5"),
    10: ("dfca349bac546f39", "486ffda0ec540f22"),
    11: ("f109b537867311e9", "f0e32e2954073497"),
    12: ("3e4d04a1f2aff52c", "15b7269a3cacc421"),
    13: ("4363197659e9f8fd", "ec4df98b2ec8975c"),
    14: ("cc40da4d157241bb", "be04f9ab6e0dc9b8"),
    15: ("2cccd9f65ed315ed", "c2c0b5729a8b3697"),
    16: ("a8885a7b12ee667d", "5fedac2b96f90039"),
    17: ("3d2d983dd18b82b1", "a52a8c8d1ab56565"),
    18: ("49836235756272e4", "e3dd54dbe498b4c1"),
    19: ("a7a4598d9f1f8931", "231a8caf3e461951"),
    20: ("2d825e239c5f26b2", "75bff8eda4f4f88c"),
    21: ("549abd3dca16f60b", "04dd125471d284ac"),
    22: ("26ba6be3dbd03880", "f927204332f2aaf5"),
    23: ("b78eb43312682614", "8a2706ddf8512b89"),
    24: ("64ea0ccde44fb3e0", "0d9668d94aa72a78"),
    25: ("cd34924165d8f779", "4bcf24ec0b01dc1d"),
    26: ("e76e5f5a565199fe", "982112dd754d512a"),
    27: ("e374fad60fd11b3b", "b8d6d9b2e1cbf4b4"),
    28: ("23e8e20c83af8d95", "6c96e9b2452efb7e"),
    29: ("b88da0c04f5276a7", "6cdd92f641a2aed8"),
    30: ("09ecb09b9a2a4390", "27bdbe97c47ed9bc"),
    31: ("7f772b0767006047", "8eef869ca3eadd0f"),
    32: ("88a313c46a387024", "85cc55ffd8ed8849"),
    33: ("ddd796c145035ff5", "1dc79bb420e1b732"),
    34: ("6b6fd5b9da325a5c", "31109728807afa79"),
    35: ("776c94b7e5630cde", "566eedf24744c03d"),
    36: ("882b8168037406dd", "7af218f517f5494b"),
    37: ("5891337e03a1b2fa", "65357af7fa31ddd1"),
    38: ("b4f68e0c624fec4b", "0cfb93fac8935d28"),
    39: ("b4406d143bcfa022", "bab4dc6d84cfebdf"),
}


# Stage, party member, class, enemy row in STAGE.UNT and counterattack frame.
DUELS = (
    (1, 2, 2, 6, "e595def3f6907483"),
    (5, 2, 2, 4, "71dae638b946743d"),
    (5, 3, 4, 14, "2a7c7f4ae1098c76"),
    (5, 4, 6, 17, "4660b55c96df6e27"),
    (16, 2, 2, 1, "773398f38dcecbb5"),
    (16, 2, 3, 7, "1379d4d171a916d0"),
    (16, 3, 4, 11, "d66f58d3c27d12a0"),
    (16, 4, 6, 15, "93909b8c285867fb"),
    (16, 5, 8, 16, "7efd9453fc61f379"),
    (16, 7, 10, 7, "1b8ec5c41cb223f5"),
    (31, 1, 1, 5, "e5de7e27a428b5fb"),
    (31, 2, 3, 9, "5d7e9605512ea293"),
    (31, 3, 4, 12, "0a101743c23cc40d"),
    (31, 3, 5, 20, "16df26e01b7e17b5"),
    (31, 4, 6, 23, "fde2d393c8c720db"),
    (31, 4, 7, 5, "e3612674c929b676"),
    (31, 5, 8, 9, "bc6294fed3c0af40"),
    (31, 5, 9, 12, "9ee25309a8aa4a83"),
    (31, 7, 10, 20, "d09dd53c20e7312a"),
    (31, 7, 11, 23, "95973453c2b11a98"),
    (31, 8, 14, 9, "01d52d15959ba56f"),
    (31, 8, 15, 12, "19a9a1d663144dc4"),
    (35, 1, 1, 5, "dd821959bb4d2784"),
    (35, 2, 3, 10, "2e33c4c7e6ee5c2c"),
    (35, 3, 4, 5, "0c4c68336af77014"),
    (35, 3, 5, 10, "725c6339c94230eb"),
    (35, 4, 6, 5, "c05d2efbf69e0d22"),
    (35, 4, 7, 10, "894786e8141795bd"),
    (35, 5, 8, 5, "87360ee798cbdb16"),
    (35, 5, 9, 10, "b1ee960a66e2c6c7"),
    (35, 7, 10, 5, "b4e12b4bcbc0aea2"),
    (35, 7, 11, 10, "78c2d883bede5121"),
    (35, 8, 14, 5, "86bff317ff6340f2"),
    (35, 8, 15, 10, "dbe114cec8f6936a"),
)


def advance(start, end, step=450):
    return "".join(click(t, 310, 260) for t in range(start, end, step))


def charged_attacks(exe, game, run, stage, enemy):
    # A charged weapon uses a separate field effect instead of the duel scene.
    # The fairy joins in Stage 2 and can change class in the later modules.
    effects = {
        5: ("71cc4c79ab821bdc",),
        16: ("e736053e14e093d5",),
        31: ("59b070284428ba5e", "cff841036974d2be", "fd27a09e9057089d"),
        35: ("bc0b21a9e8993229", "c7d3058a3387610a", "0b40f0c6dbd7e05d"),
    }
    equipment = ((3, 4 if stage < 22 else 5, 30), (7, 11, 54), (8, 15, 57))
    for expected, (actor, form, item) in zip(effects[stage], equipment):
        duel(game, run, stage, actor, form, enemy)
        path = run / "SAVE14.DAT"
        data = bytearray(path.read_bytes())
        unit = 3686 + (actor - 1) * 50
        data[unit + 10] = 1
        data[unit + 16] = data[unit + 48] = item
        path.write_bytes(data)
        events = attack(330 if actor == 8 else 268) + clicks((27600, 300, 250), (28800, 300, 250))
        play(exe, run, events, {31200: expected})


def north_gate(exe, game, run):
    # Move the two leaders and Pavel near the gate after clearing the guards.
    data = bytearray((game / "SAVE14.DAT").read_bytes())
    struct.pack_into("<2H", data, 0, 10, 0)
    data[4636:6786] = bytes(2150)
    data[6834:10434] = bytes(3600)
    for slot, x, y in ((1, 19, 3), (2, 20, 3), (19, 19, 4)):
        struct.pack_into("<2H", data, 3690 + (slot - 1) * 50, x, y)
        data[6834 + y * 60 + x] = slot
    (run / "SAVE14.DAT").write_bytes(data)
    (run / "SAVEFS.IDX").write_bytes((game / "SAVEFS.IDX").read_bytes())
    events = load(15) + FIELD + clicks((23000, 315, 104), (24500, 477, 268),
                                       (26200, 317, 48), (27800, 317, 48))
    trace = play(exe, run, events + advance(29700, 201900, 530), {
        40900: "ba6f78278f39caea",
        62000: "64098836c5b04c65",
        87000: "9bd9b23e4c247587",
        180000: "ea3ff71d6cde2594",
        202000: "ed5c1a548dc3c276",
    })
    assert "exit 2 0000 next 2" in trace and "MIMIC 0300 save14.dat 10634" in trace
    assert (run / "SAVE14.DAT").read_bytes()[4:6] == b"\1\0"


def ending(exe, run):
    # Finish the first form. End the turn to let GAME5 write the transformed
    # boss and the result of its counterattack to the automatic slot.
    events = ATTACK + advance(36200, 56001)
    events += clicks((58600, 300, 190), (61000, 310, 260), (62300, 350, 220, 2),
                     (63600, 393, 230), (64600, 416, 190))
    trace = play(exe, run, events + advance(66400, 92001, 880), {
        31000: "8ad2dd757cba98e8",
        66300: "9dec8673e0739a58",
        74300: "b9523d519f69041c",
        79300: "141160875926e4de",
    })
    assert "MIMIC 0300 save14.dat 10634" in trace
    path = run / "SAVE14.DAT"
    data = bytearray(path.read_bytes())
    assert struct.unpack_from("<HH", data, 5486 + 24) == (28, 48)
    assert struct.unpack_from("<H", data, 20)[0] == 2
    struct.pack_into("<H", data, 5486 + 32, 1)
    path.write_bytes(data)
    # Restart and finish the second form. Leave the credit roll uninterrupted.
    events = ATTACK + advance(36200, 151001) + clicks((282000, 310, 260), (300000, 310, 260))
    trace = play(exe, run, events, {
        160000: "4a5bcf3dba27c9c9",
        240000: "4a4564fe3ffcae33",
        320000: "af6367f687b64504",
    })
    assert "MIMIC 0202 ending.msg" in trace and "exit 6 0000 next 0" in trace


def check(exe, game, work, simplified, sell, end_turn, overview):
    # Each GAME executable has a separate copy of the field and save code.
    # Repeat the same commands on a map loaded by each of the four later ones.
    checks = (
        (5, 4, "780e35348ddb0c71", "5f06374b251c8c45", "1a18f145f3b4b257", "f5023f02fcd7a24a"),
        (16, 1, "fb8fa129741fdb47", "a84d4fe6b8f48ac5", "8f1e3e017489abd0", "f5023f02fcd7a24a"),
        (31, 12, "54a53ede378f7070", "9d1603a97793cecb", "2c2522dd7757d53e", "98ef51d0732e65dd"),
        (35, 10, "193e6fda4e23cdb0", "84bdc4958f91517c", "8a917622c4c369ae", "98ef51d0732e65dd"),
    )

    def route(group):
        run = directory(work, "campaign-")
        package_assets(game, run)
        stage, enemy, fast, saved, turn, party = checks[group]
        duel(game, run, stage, 1, 0, enemy)
        play(exe, run, simplified, {37000: fast})
        trace = play(exe, run, load(15) + SAVE + EXIT, {31000: saved, 45100: "af6367f687b64504"})
        assert f"exit {group + 3} 0000 next 0" in trace and "exit 0 4c00" in trace
        assert "MIMIC 0300 save00.dat 10634" in trace
        assert (run / "SAVE00.DAT").read_bytes()[4:6] == struct.pack("<H", stage - 1)
        play(exe, run, sell, {31500: "d166b5a2e94a6876"})
        play(exe, run, overview, {32200: party})
        trace = play(exe, run, end_turn + advance(26300, 59700, 1100), {31000: turn})
        assert "MIMIC 0300 save14.dat 10634" in trace
        charged_attacks(exe, game, run, stage, enemy)
        for stage, actor, form, enemy, expected in DUELS[group::4]:
            duel(game, run, stage, actor, form, enemy)
            play(exe, run, attack(330) if form == 15 else ATTACK, {33000: expected})
        for stage in range(group + 2, 41, 4):
            prepare(game, run, stage)
            if stage == 40:
                ending(exe, run)
                continue
            battle, aftermath = FRAMES[stage]
            trace = play(exe, run, ATTACK + advance(36200, 62000), {31000: battle, 62000: aftermath})
            module = 3 + (stage >= 16) + (stage >= 22) + (stage >= 34)
            assert f"load {module}\n" in trace and "MIMIC 0202 save14.dat" in trace
            assert " -1\n" not in trace and "exit 0 4c34" not in trace

    # Each worker owns a separate copy of the disc, files and saves.
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(route, range(4)))

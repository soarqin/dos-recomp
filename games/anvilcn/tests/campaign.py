"""Play prepared saves through the normal title, load and world screens."""

import hashlib
import os
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay
from .smoke import LOAD, events
from .scenes import ARMOR, ENCOUNTERS, FEATURES, ITEMS, PACK, PEOPLE, SPELLS, TRAVEL, WEAPONS


# Version 1, 125 signed global variables and 59 journal records of 41 bytes.
# The 524-byte player is followed by optional carried objects, then the
# original LEV records. There is no file checksum. See 429B96..429D01.
PLAYER = 0x42A0 + 59 * 41
OBJECTS = PLAYER + 524
VARIABLES = 0x41A4


def saved(run, index):
    data = (run / f"SAVES/save{index:02}.dat").read_bytes()
    if (struct.unpack_from("<IH", data, VARIABLES - 6) != (1, 125)
            or struct.unpack_from("<H", data, 0x429E)[0] != 59
            or data[OBJECTS + 69:OBJECTS + 73] != b"LEV."):
        raise AssertionError("Changed base save format")
    return data


def position(source, level, x, y, facing):
    state = bytearray(source)
    struct.pack_into("<II", state, PLAYER + 4, x, y)
    struct.pack_into("BB", state, PLAYER + 64, facing, level)
    return state


def outside(source, node, direction, flags=2):
    state = bytearray(source)
    struct.pack_into("<I", state, PLAYER, flags)
    state[PLAYER + 65] = 255
    struct.pack_into("BB", state, PLAYER + 109, node, direction)
    return state


def carry(state, *objects):
    # The base inventory occupies 146..148. 429C3F reads the cursor, then
    # equipped items and finally pack lists. Use the allocation defaults at
    # 40D788 and the item-specific resource and weight from 40D950.
    if state[PLAYER + 34:PLAYER + 56] != b"\xff" * 22:
        raise AssertionError("Expected empty cursor, equipment and loose inventory")
    records = bytearray()
    weight = struct.unpack_from("<I", state, PLAYER + 348)[0]
    charges = {19: 6, 26: 24, 173: 50, 185: 50, 186: 50, 189: 3, 191: 12, 192: 8, 193: 3}
    for index, (slot, item, mass) in enumerate(sorted(objects)):
        struct.pack_into("<H", state, PLAYER + 34 + 2 * slot, 149 + index)
        records += struct.pack("<iiIHH7B", -1, -1, 0x8006011D + item, item,
                               0xFFFF, 3, 1, 0, 3, 0, mass, charges.get(item, 0))
        weight += mass
    struct.pack_into("<I", state, PLAYER + 348, weight)
    state[OBJECTS:OBJECTS] = records
    return state


def script(actions, ticks, interval=115, extra=()):
    commands = [*LOAD, *ticks, *extra]
    for i, action in enumerate(actions):
        if action:
            t = 1140 + i * interval
            commands.append((t, action) if isinstance(action, int) else (t, *action))
    return events(*sorted(commands, key=lambda cmd: cmd if isinstance(cmd, int) else cmd[0]))


def link_or_copy(src, dest):
    try:
        os.link(src, dest)
    except OSError:
        shutil.copyfile(src, dest)


def prepare(source, name, state, options=0):
    # Only share immutable resources from the isolated replay tree. Each
    # process gets independent writable directories and a single menu slot.
    dest = source / name
    for sub in ("CD", "DATA", "WORK/GSR", "SAVES"):
        (dest / sub).mkdir(parents=True, exist_ok=True)
    for file in (source / "CD/AOD.iso", *sorted((source / "DATA").glob("RES.*")),
                 source / "CHINESE.15", *source.glob("*.BNK")):
        link_or_copy(file, dest / file.relative_to(source))
    shutil.copyfile(source / "HMISET.CFG", dest / "HMISET.CFG")
    if options:
        (dest / "DATA/options.dat").write_bytes(struct.pack("<I3B", options, 40, 0, 0))
    (dest / "SAVES/save00.dat").write_bytes(state)
    return dest


def checkpoint(path, ticks):
    digest = hashlib.sha256()
    for tick in ticks:
        digest.update((path / f"frame{tick}.bmp").read_bytes())
    return digest.hexdigest()[:24]


def check(exe, source):
    palace = saved(source, 3)
    cellar = saved(source, 4)

    def run(name, state, commands, ticks, expected, options=0, required=(), sound=None):
        dest = prepare(source, name, state, options)
        if sound is not None:
            digital, midi = sound
            cfg = dest / "HMISET.CFG"
            data = cfg.read_bytes()
            if not digital:
                data = data.replace(b"0xe015", b"0xFFFFFFFF")
            if not midi:
                data = data.replace(b"0xa001", b"0xFFFFFFFF")
            if name == "fm":
                data = data.replace(b"0xa001", b"0xa002")
            cfg.write_bytes(data)
        trace = replay.replay(exe, dest, commands)
        if sound is not None:
            if ("pcm=0 " not in trace) != digital or ("midi=0\n" not in trace) != midi:
                raise AssertionError(f"{name} driver activity: {trace[-160:]}")
        actual = checkpoint(dest, ticks)
        if actual != expected or "exit 0 tick" not in trace:
            raise AssertionError(f"{name} frames {ticks}: {actual}\n{trace[-200:]}")
        if required and replay.coverage_dir:
            bitmap = (dest / "blocks.bin").read_bytes()
            keys = (replay.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
            for pc in required:
                if not bitmap[keys.index(f"anvilcn {pc:08x}")]:
                    raise AssertionError(f"{name} missed {pc:08x}")
        return dest

    def scenes():
        for level, x, y, direction, expected in ENCOUNTERS:
            ticks = (1010, 1430, 1910)
            actions = ((159, 102), (154, 97, 2), 38, 19, 72, 75, 30)
            yield (f"encounter-{level}", position(palace, level, x, y, direction),
                   script(actions, ticks), ticks, expected)
        for npc, level, x, y, direction, expected in PEOPLE:
            base = cellar if level == 1 else palace
            ticks = (1010, 1240, 1680, 2020)
            actions = ((152, 100), (296, 42), 1, 1, 1, 1, 1, 1)
            yield (f"npc-{npc}", position(base, level, x, y, direction),
                   script(actions, ticks), ticks, expected)
        for node, direction, expected in TRAVEL:
            ticks = (1010, 1330, 1720)
            yield (f"travel-{node}-{direction}", outside(palace, node, direction),
                   script((72, 1, 75, 77, 30), ticks), ticks, expected)
        # The four socket handlers update different world variables at 41E958.
        for node, direction, item, pc, expected in (
            (36, 0, 208, 0x41E990, "663ddea9a4f42e7ce507c90c"),
            (38, 12, 206, 0x41E9F7, "ce522b06cf6480602dcc7b54"),
            (40, 4, 205, 0x41EA5E, "71d3e8c11b8ab62ffe611df5"),
            (42, 8, 207, 0x41EAC1, "df78be9dde73440daf9fb163"),
        ):
            state = carry(outside(palace, node, direction), (0, item, 1))
            ticks = (1050, 1210, 1420, 1880)
            actions = ((165, 106), 72, 1, 75, 77, 30)
            yield (f"socket-{node}", state, script(actions, ticks, 120), ticks, expected, 0, (pc,))
        for kind, level, x, y, direction, expected in FEATURES:
            base = cellar if level == 1 else palace
            ticks = (1060, 1340, 1600, 1950)
            actions = (25, (160, 88), (160, 140), 34, 72, 72, 77, 72)
            span = (0x401C76,) if (level, x, y) in ((5, 27, 25), (5, 10, 31)) else ()
            yield (f"feature-{kind}-{level}-{x}-{y}", position(base, level, x, y, direction),
                   script(actions, ticks, 100), ticks, expected, 0, span)
        # 41F443 checks weapon XP first, then magic. Exit through the same
        # gate at (51,19) and spend each earned point via the original panel.
        for weapon, magic, pc, expected in (
            (2499, 499, 0x41F468, "f656de3d6baa07f6ffbcd710"),
            (2500, 499, 0x41F45F, "d49fccbf259c9daa294b2c09"),
            (2499, 500, 0x41F45F, "a32c619ee29db05961f6dbad"),
            (2501, 501, 0x41F45F, "1c0c49d027ab2d36e19fba81"),
        ):
            state = position(palace, 2, 50, 19, 1)
            struct.pack_into("<II", state, PLAYER + 340, weapon, magic)
            ticks = (1610, 1850, 2100, 2410, 2630)
            actions = (72, None, None, None, (105, 72 if magic == 500 else 85),
                       (228, 183), (105, 72), (228, 183), None, 30)
            yield (f"xp-{weapon}-{magic}", state, script(actions, ticks, 160), ticks, expected,
                   0, (pc,))
        yield from map_output(palace, cellar)
        yield from crossings(palace)
        yield from endings(palace)

    # A process holds one 506 MiB data image. Bound simultaneous mounts.
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(run, *args) for args in scenes()]
        for job in jobs:
            job.result()
    check_maps(source)
    # Let the wizard teach healing and the water spell. Use text dialogue
    # and let the game serialize the learned spell state to a new slot.
    questions = ([(155, 92), (295, 41)] + [57] * 4 + [(295, 56)] + [57] * 8
                 + [(296, 67)] + [57] * 38 + [(295, 84)] + [57] * 19 + [(295, 145)] + [57] * 16)
    save = [(10800, 1), (11300, 60), (11600, 125, 137), (11700, 35, 57), (11800, 36), (11900, 28)]
    ticks = (11000, 11390, 11640, 12100)
    wizard = run("wizard", position(palace, 0, 24, 37, 0), script(questions, ticks, 100, save),
                 ticks, "021c61a420015bcf40649986", 0xBE)
    mage = saved(wizard, 1)
    if mage[0x4D14] != 1 or mage[0x4D1B] != 1:
        raise AssertionError("Wizard did not teach both spells")
    with ThreadPoolExecutor(max_workers=4) as pool:
        mission = pool.submit(departure, run, mage)
        cases = [*battles(mage), *inventory(mage, palace, cellar),
                 *revisit(mage, palace), *audio_cases(mage), *shortcuts(mage, palace, cellar)]
        battles_run = [pool.submit(run, *args) for args in cases]
        for job in battles_run:
            job.result()
        mission.result()
    print(f"Checked {len(jobs) + len(battles_run) + 4} campaign menu loads")


def battles(mage):
    # Replay the same fight with each spell selected on the first page.
    # 411C68 maps 28 spell ids to 24 unique indices. 411D61 increments
    # the spell count. 405368 starts the page at the first learned index.
    ticks = (1060, 1260, 1420, 1660, 1890, 2090)
    actions = ((310, 75), (149, 97), None, None, None, None, (310, 75, 2), None, 1)
    for i, expected in enumerate(SPELLS):
        state = position(mage, 3, 14, 5, 0)
        state[PLAYER + 248:PLAYER + 272] = bytes(int(j == i) for j in range(24))
        struct.pack_into("<4I", state, PLAYER + 283, 1, 1, 1, i)
        struct.pack_into("<4H", state, PLAYER + 56, 65, 150, 500, 500)
        yield (f"spell-{i}", state, script(actions, ticks, 107), ticks, expected)
        if i == 9:
            # The zero-SP check at 41FD48 precedes the gesture. An
            # interrupted cast and a successful freeze take separate paths.
            for sp, hit, digest in (
                (0, 0x41FD52, "1d7cd68cedf002e2136629df"),
                (1, 0x41FDBC, "4199cd080e1eb5357670249f"),
                (66, 0x41FDC9, "e458df2c7b2e04def24b0d0c"),
            ):
                variant = state.copy()
                struct.pack_into("<H", variant, PLAYER + 60, sp)
                yield (f"ice-{sp}", variant, script(actions, ticks, 107), ticks, digest,
                       0, (hit,))
            book = ((310, 75, 2), (137, 184), (179, 163), (202, 185),
                    (41, 179), (116, 35), (175, 104), 1)
            pages = (1060, 1370, 1640, 1930, 2230)
            yield ("ice-book", state, script(book, pages, 120), pages, "d191d7c122257141c25c7e3d")

    ticks = (1050, 1350, 1690, 2200, 2450)
    actions = (38, (156, 106), 38, 38, (156, 106), 19, 38, 38, 38, 38, 46)
    for item, mass, expected in WEAPONS:
        state = carry(position(mage, 3, 14, 5, 0), (7, item, mass))
        yield (f"weapon-{item}", state, script(actions, ticks, 122), ticks, expected)


def departure(run, mage):
    # Carry the flags and equipment from the wizard through two new
    # original saves. Move only between rooms, before initiating dialogue.
    questions = ([(154, 110), (295, 42)] + [57] * 12 + [(295, 56)] + [57] * 10
                 + [(295, 122)] + [57] * 12)
    ticks = (3700, 4100, 4600, 5000, 5450, 6050)
    save = [(5300, 60), (5560, 124, 137), (5670, 35, 57), (5770, 36), (5860, 28)]
    smith = run("armorer", position(mage, 1, 12, 9, 1), script(questions, ticks, 100, save),
                ticks, "d83acb30af991ed87af036fc", 0xBE)
    armed = (smith / "SAVES/save01.dat").read_bytes()
    if len(armed) != 38695 or struct.unpack_from("<H", armed, OBJECTS + 12)[0] != 8:
        raise AssertionError("Expected the armorer's weapon")
    questions = [46, (35, 82), 1, (157, 118)]
    for y, spaces in ((42, 9), (56, 9), (68, 8), (81, 14), (93, 15),
                      (106, 15), (118, 14), (131, 16)):
        questions.extend([(296, y)] + [57] * spaces)
    ticks = (2700, 8800, 10800, 11700, 12200, 12900)
    save = [(12000, 60), (12260, 124, 137), (12370, 35, 57), (12470, 36), (12560, 28)]
    elder = run("elder", position(armed, 1, 8, 17, 2), script(questions, ticks, 100, save),
                ticks, "838249e266d9f8d489d289ce", 0xBE)
    # Normal cold load without any changes to the mission save.
    depart = (elder / "SAVES/save01.dat").read_bytes()
    if depart[0x4D00] != 1:
        raise AssertionError("Elder did not open the way")
    ticks = (1320, 1690, 1940, 2230, 2660, 3160, 3800)
    cellar = run("passage", depart, script([77] + [72] * 7 + [30], ticks, 150), ticks,
                 "2e116a42898c23cd9732c3ce", 0xBE)
    if not (cellar / "WORK/LEV.003").is_file():
        raise AssertionError("Missing Gryphon Keep level state")


def inventory(mage, palace, cellar):
    # Keep the mouse down while the eye displays the current item data.
    ticks = (1290, 1324, 1380, 1570, 1950, 2120)
    commands = events(*LOAD, (1140, 46), 1290, (1315, "m 66 35 0"), (1320, "m 66 35 1"),
                      1324, (1365, "m 66 35 0"), 1380,
                      (1500, 280, 46), 1570, (1680, 282, 93), (1860, 1), 1950, 2120)
    for item, mass, expected in (
        (1, 10, "0ece230345b4ca9522d269ae"),
        (19, 7, "da0aeec652c268dd2ab97029"),
        (102, 0, "540c812a6ba7989dc4ee020b"),
        (115, 1, "e194bc2b1ab63cd84ba18515"),
    ):
        state = carry(position(palace, 0, 14, 10, 0), (0, item, mass))
        yield (f"examine-{item}", state, commands, ticks, expected)

    # Use the same enemy or empty corridor and change one item per load.
    ticks = (1060, 1320, 1580, 1880)
    actions = (38, None, 38, None, 46, (47, 81), (146, 47, 2), 1)
    for item, mass, expected in ITEMS:
        state = outside(palace, 70, 4) if item == 214 else position(mage, 3, 14, 5, 0)
        yield (f"use-{item}", carry(state, (7, item, mass)), script(actions, ticks, 100),
               ticks, expected)

    # Using 211 plays silent effect 0x75. With 210 in the other hand
    # at the correct location, the original code also sets variable 123.
    for other, expected in ((False, "2d76a0c8f325211c1a91cdd6"), (True, "fe647264787a18fc97b281d9")):
        objects = [(7, 211, 1)]
        if other:
            objects.append((8, 210, 3))
        state = carry(position(mage, 5, 1, 17, 2), *objects)
        yield (f"silent-{other}", state, script(actions, ticks, 100), ticks, expected, 0,
               (0x4255D0,) if other else (0x42553D,))

    ticks = (1050, 1240, 1380, 1550, 1740, 1880, 2060, 2220)
    actions = (46, (55, 85), (55, 85, 2), 46, (300, 45), (70, 110), 1)
    for item, mass, expected in ARMOR:
        state = carry(position(palace, 0, 14, 10, 0), (0, item, mass))
        yield (f"equip-{item}", state, script(actions, ticks, 160), ticks, expected)

    ticks = (1050, 1410, 1760, 2120, 2550)
    actions = (46, (60, 85), (60, 85, 2), (60, 85), (148, 40), (148, 40, 2),
               (148, 40), (26, 75), (285, 40, 2), 1, 32, 34)
    for item, mass, expected in PACK:
        state = carry(position(mage, 3, 14, 5, 0), (0, item, mass))
        yield (f"pack-{item}", state, script(actions, ticks, 120), ticks, expected)

    ticks = (1170, 1490, 1920, 2450, 2820, 3320)
    menus = (
        ("map", "cde860a7e9d4da39df1fc572",
         (30, (293, 150), (122, 100), 30, 48, 46, 28, (124, 100, 2), (269, 174), (296, 152), 1)),
        ("map-note", "ae3beae50ba2c59b7d2fdc4c",
         (30, (263, 158), (167, 82), 30, 48, 46, 28, (167, 82, 2), (267, 179), (304, 152), 1)),
        ("info", "775d2e9d66851a0e8771f93d",
         (46, (279, 50), (278, 80), (265, 111), (288, 111), (195, 110), (172, 110),
          (212, 110), (237, 110), (141, 110), (195, 56))),
        ("options", "68ae85eb2ec9c7ec1786ade7",
         (61, (26, 98), (26, 114), (26, 132), (32, 146), (32, 163), (30, 35), (30, 48),
          (30, 62), (30, 75), (155, 65), (158, 118), (143, 174), (138, 189), 1, 47, 59, 61)),
    )
    for label, expected, actions in menus:
        yield (label, cellar, script(actions, ticks, 120), ticks, expected)

    state = position(mage, 3, 14, 5, 0)
    struct.pack_into("<H", state, PLAYER + 56, 1)
    ticks = (1010, 1570, 2600, 3800, 5700)
    yield ("defeat", state, script((), ticks), ticks, "aed965d8aeff49c79e543c4b")

    for count, expected in ((16, "9f6d3055872173ce9b09db23"), (24, "ead204767099361a9d7c173e")):
        state = position(mage, 3, 14, 5, 0)
        state[PLAYER + 248:PLAYER + 272] = bytes(int(j < count) for j in range(24))
        struct.pack_into("<II", state, PLAYER + 283, count, 1)
        for i in range(count // 4):
            struct.pack_into("<II", state, PLAYER + 291 + 8 * i, 4, 4 * i)
        struct.pack_into("<4H", state, PLAYER + 56, 65 if count == 24 else 150, 150, 500, 500)
        if count == 24:
            ticks = (1080, 1320, 1660, 2050, 2400)
            actions = ((309, 75, 2), (193, 185), (185, 180), (150, 103, 2),
                       (277, 100, 2), (45, 26), (126, 171), 1)
            interval = 145
        else:
            ticks = (1060, 1440, 1970, 2300)
            actions = (46, (260, 140), 1, (307, 93, 2), (267, 170), (201, 190),
                       (28, 153), (156, 113), 1, 1)
            interval = 110
        yield (f"pages-{count}", state, script(actions, ticks, interval), ticks, expected)


def revisit(mage, palace):
    # Longer exchanges that reached new blocks after the first map survey.
    locations = {n: (n, x, y, facing) for n, x, y, facing, _ in ENCOUNTERS}
    for level, expected in ((4, "7b374c9b6b9ff182606688fe"), (11, "b1d262747ca4b99f1e413417"),
                            (15, "8c3c347d55fa93c99fd16792"), (16, "e7b91b86737ca0c745b4e325")):
        state = carry(position(mage, *locations[level]), (7, 22, 13))
        ticks = (1290, 1730, 2200, 2700, 3170)
        actions = [38] * 20 + [34, 46, (146, 56)]
        yield (f"melee-{level}", state, script(actions, ticks, 86), ticks, expected)
    contacts = {npc: (n, x, y, facing) for npc, n, x, y, facing, _ in PEOPLE}
    for npc, expected in ((32, "ea1852bbf927debd944e1afa"), (36, "e6ac4780020a80fc7529111e"),
                          (24, "45fffbfbda595701ee2a72e2")):
        ticks = (1270, 1600, 1940, 2350, 2750, 3100)
        actions = [(154, 115), (296, 42)] + [57] * 10 + [(296, 56)] + [57] * 11
        yield (f"contact-{npc}", position(mage, *contacts[npc]),
               script(actions, ticks, 80), ticks, expected, 0xBE)
    for node, bearing, expected in (
        (1, 4, "90b0e8221794383efa663cbd"), (18, 0, "bc113d1c2c643c8707291d8f"),
        (48, 4, "fa36c205c6dcaaa6883d57ca"), (54, 0, "6453d3149a08b67cd34aeea1"),
    ):
        ticks = (1220, 1680, 2210, 2660, 3000)
        actions = (72, 72, 72, 72, 72, 75, 75, 77, 77, 77, 77, 72, 46, 1, 30)
        yield (f"walk-{node}", outside(palace, node, bearing), script(actions, ticks, 118),
               ticks, expected)


def map_output(palace, cellar):
    # Options bit 2 selects a printer. With it clear, the map writes a
    # numbered text file. Repeat to check reopening an existing file.
    ticks = (1050, 1240, 1450, 1720, 2070)
    twice = (30, (266, 183), None, (266, 183), None, 1)
    other = (30, (297, 165), (266, 183), None, 1)
    for name, state, actions, options, pc, expected in (
        ("export-1", cellar, twice, 0x7A, 0x41B4A5, "d870b058bae3bdc633d81915"),
        ("export-0", palace, twice, 0x7A, 0x41B4A5, "1764fb3946b600968d1c3d48"),
        ("export-floor", cellar, other, 0x7A, 0x41B4A5, "6aca651747803ce6c2393a2d"),
        ("printer", cellar, twice, 0x7E, 0x41B443, "d1e00aeff0fb9d28d0906856"),
    ):
        yield (name, state, script(actions, ticks, 145), ticks, expected, options, (pc,))


def check_maps(source):
    for name, floor, expected in (
        ("export-1", 1, "c51d33bb95ed181485a1d5e32d222267eb28a11976de09c804649eb6a19e41e8"),
        ("export-0", 0, "d9ec226ea07641ca7fc81345f19d8e154a75dfee92002b0d49c05d620facf352"),
        ("export-floor", 0, "3a3b2d544f7a9dbc1c1d99e51aa00ade0ba218459c779ada5f8ce53b8470145e"),
    ):
        directory = source / name / "automaps"
        target = directory / f"auto{floor:02}.txt"
        if list(directory.iterdir()) != [target] or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise AssertionError(f"Unexpected automap output for {name}")
    if (source / "printer/automaps").exists():
        raise AssertionError("Printer output created a disk map")


def shortcuts(mage, palace, cellar):
    guard = position(mage, 3, 14, 5, 0)
    world = outside(palace, 14, 4)
    cases = (
        ("map-keys", cellar, "35a69e016a6e206ec9d42336",
         (30, 72, 75, 77, 80, 68, 68, 62, 1, 30, 60, 1)),
        ("erase-note", cellar, "3bf21587521da826c5a40bf1",
         (30, (263, 158), (167, 82), 30, 48, 14, 46, 28, (167, 82, 2), 14, 14, 1)),
        ("strafe", guard, "0bc391a3eb306029fb223335", (79, 81, 80, 75, 77, 23, 20, 47, 62, 1, 88)),
        ("map-panels", cellar, "c4f6adb089f463660f736448", (30, 60, 1, 30, 61, 1, 30, 62, 1)),
        ("world-info", world, "7caa2a45c8ceac0c9069244f", (47, 47, 23, 23, 20, 20, 62, 1, 60, 1, 61, 1)),
        ("slot-keys", cellar, "bd3fff01b5e82f4af3f4d5c8",
         (60, (120, 137), 14, 30, 48, 28, 28, 1, 60, (283, 89), (90, 135), 28)),
        ("select-note", cellar, "0baa39462a9c5294287370b4",
         (30, (263, 158), (167, 82), 30, 48, 46, 28, (167, 82), 30, 48, 46, 28, (167, 82, 2), 1)),
        ("map-floor", cellar, "722b25b53cae72cb0fb56e11",
         (30, (297, 165), 72, 75, 77, 80, 61, 1, 62, 1, 60, 1)),
        ("map-toggle", cellar, "d5eeb4a4622100cd32941c35", (30, 68, 68, 72, 80, 75, 77, 46, 1, 30, 60, 1)),
        ("map-edge", palace, "43cfb46238fc61167c3b5a46",
         [30] + [72] * 4 + [80] * 7 + [75] * 6 + [77] * 10 + [1]),
        ("function-keys", cellar, "55c19baaa7140c1e2f1b73e1", (*range(59, 69), 87, 88, 1)),
        ("world-keys", world, "e3b6dcdf44b6db2164fd975e",
         (47, 23, 20, 25, 32, 34, 72, 75, 77, 80, 79, 81, 88, 87, 1)),
        ("world-map", world, "fbf5451d752fbf192c8f0d8d", (30, 68, 72, 75, 77, 80, 68, 1, 23, 20, 47, 1)),
    )
    for name, state, expected, actions in cases:
        end = 1140 + len(actions) * 138
        ticks = (*range(1240, end, 276), end + 30)
        yield (name, state, script(actions, ticks, 138), ticks, expected)

    ticks = (1190, 1330, 1460, 1640, 2130, 2630)
    commands = script((47, 47, 47, 61, 1, 47, 38, 19, 23, 62), ticks, 150)
    yield ("toggle-view", position(palace, 3, 14, 5, 0), commands, ticks,
           "9fc27681208f843a9dc81c77", 0x7C, (0x4054B4,))

    # T checks the square ahead before throwing. Move away from the
    # guard to open a clear lane and compare the cursor objects there.
    ticks = (1240, 1516, 1792, 2068, 2344, 2412)
    commands = script((20, 72, 34, 20, 32, 75, 77, 19, 23), ticks, 138)
    yield ("blocked-throw", carry(guard.copy(), (0, 1, 10)), commands, ticks,
           "e3c87534323380e13b4e65dd", 0, (0x407E6E,))
    ticks = (1240, 1516, 1792, 2068, 2344, 2620, 2688)
    commands = script((23, 81, 79, 72, 75, 80, 77, 34, 20, 23, 1), ticks, 138)
    for item, mass, pc, expected in (
        (17, 1, 0x407E48, "f2e5c8e908be647ab45b2835"),
        (20, 1, 0x407E48, "0d7f5d9a674dbbd00ab81429"),
        (21, 1, 0x407E20, "745e13e1a23df1453121dc41"),
        (115, 1, 0x407E48, "e8dc336c1fac836b8e7658bd"),
        (173, 0, 0x407E86, "1064b1fa05cbfe5cc85eb5eb"),
    ):
        state = carry(guard.copy(), (0, item, mass))
        yield (f"throw-{item}", state, commands, ticks, expected, 0, (pc,))


def audio_cases(mage):
    # DOS SOS uses -1 for an absent device. Select FM to exercise bank
    # loading separately from the Roland configuration of the installation.
    state = position(mage, 3, 14, 5, 0)
    ticks = (1010, 1490, 1850)
    commands = script((38, 72, 30, 1, 61), ticks, 125)
    for name, digital, midi, expected in (
        ("muted", False, False, "0ec6e2ddb886139fc1352514"),
        ("no-midi", True, False, "373303e712c331e91cb473e8"),
        ("no-digital", False, True, "9139821aee762f356f7d7e57"),
        ("fm", True, True, "c175ede987b0018d37e723e9"),
    ):
        yield (name, state, commands, ticks, expected, 0, (), (digital, midi))


def crossings(palace):
    ticks = (1060, 1240, 1560, 1980, 2510)
    # The exit cell is one step ahead of the saved position. Cover both
    # directions of the two cinematic links between maps.
    for level, x, y, facing, pc, expected in (
        (6, 24, 1, 0, 0x410996, "6ce34a51a8430687ab1a7117"),
        (8, 32, 48, 0, 0x4109F3, "d458b7042df3975c3e5b3135"),
        (11, 56, 18, 0, 0x410A5B, "ef381a90edb42e7873602e45"),
        (13, 4, 37, 0, 0x410AC3, "b3f889210052d1e6cdb25845"),
    ):
        commands = script([72] + [None] * 8 + [30], ticks, 130)
        yield (f"cross-{level}", position(palace, level, x, y, facing),
               commands, ticks, expected, 0, (pc,))

    # The overland renderer checks quest variables 11, 22 and 98 and
    # the hero index before selecting the animation name for a crossing.
    ticks = (1030, 1320, 1620, 1960, 2290)
    commands = script((72, 75, 77, 30, 59, 59, 1), ticks, 145)
    for node, bearing, pc, expected in (
        (2, 4, 0x41E763, "7e3f1bbb1c1552458a9c2b5e"),
        (3, 4, 0x41E780, "9695955e0d1534b26f5e81fc"),
        (13, 0, 0x41E79C, "ac58211f09d64e7081b805c6"),
        (30, 12, 0x41E6D8, "2bd210d27e938863cfa8db4d"),
        (53, 12, 0x41E5EB, "b696cc7fff6d86120c2eb522"),
        (55, 8, 0x41E684, "20c09ae169d50ac839aa773c"),
        (62, 4, 0x41E59D, "b03c6a1636f31650b2bd5eaa"),
        (65, 12, 0x41E54A, "4152c5a653e7610b3c5be24c"),
    ):
        state = outside(palace, node, bearing)
        if node in (2, 3):
            struct.pack_into("<h", state, VARIABLES + 2 * 11, 5)
        elif node == 13:
            struct.pack_into("<h", state, VARIABLES + 2 * 22, 255)
        elif node in (62, 65):
            struct.pack_into("<h", state, VARIABLES + 2 * 98, 0)
        yield (f"crossing-{node}", state, commands, ticks, expected, 0, (pc,))

    # Use the values written by each socket handler. The south exit
    # from node 36 changes when the last of the four has been filled.
    ticks = (1030, 1380, 1750, 2150, 2860, 3500)
    for count, pc, expected in (
        (3, 0x41E3DE, "d413380fcadf9473ef560a69"),
        (4, 0x41E3CF, "dd94c9b9c26f5932a08dd101"),
    ):
        state = outside(palace, 36, 8)
        for variable in (35, 38, 41, 44)[:count]:
            for offset in range(2 if variable == 44 else 3):
                struct.pack_into("<h", state, VARIABLES + 2 * (variable + offset), 16 + offset)
        yield (f"gate-{count}", state, script((72,), ticks), ticks, expected, 0, (0x41E3B1, pc))

    ticks = (1240, 1390, 1540, 1700, 1900, 2250)
    commands = script((47, 47, 59, 59, 61, 1, 30, 1), ticks, 145)
    yield ("world-view", outside(palace, 14, 4), commands, ticks,
           "6244a8bf7d15dc5f792a65ce", 0x7C, (0x41ED0A,))

    # The wheel changes the facing differently for different approaches.
    ticks = (1060, 1240, 1560, 1980, 2510)
    for bearing, expected in ((1, "847560b502bddd4a03064563"), (7, "f2319235961731829b468d3e"),
                              (12, "597a063f7b5c013fa991c11d"), (14, "7bbc536991b36f605d983ff5")):
        state = carry(outside(palace, 16, bearing), (7, 230, 1))
        commands = script([38] + [None] * 8 + [72], ticks, 130)
        yield (f"wheel-{bearing}", state, commands, ticks, expected, 0, (0x425740,))

    # World spell 15 is the first icon on the world screen. Node 4
    # facing east is the only place where it builds the causeway.
    for spell, node, expected in (
        (15, 4, "a5d7385b2a784a776e36e8de"), (15, 3, "89ad17830cd9d1c3f39ad40f"),
        (16, 3, "ab5e7d377065d29b40f77fb7"), (0, 3, "7615c63af3adca20e2d0dbd5"),
    ):
        state = outside(palace, node, 4)
        state[PLAYER + 248 + spell] = 1
        struct.pack_into("<4I", state, PLAYER + 283, 1, 1, 1, spell)
        struct.pack_into("<HH", state, PLAYER + 60, 500, 500)
        commands = script([(307, 75)] + [None] * 8 + [72], ticks, 130)
        yield (f"causeway-{spell}-{node}", state, commands, ticks, expected,
               0, (0x4211E3,) if node == 4 else ())

    for node, bearing, pc, expected in (
        (36, 0, 0x41EAFC, "f092ff5b794b38d464d5db8b"),
        (86, 4, 0x41E024, "b9f1f4acbe416d562a79737f"),
    ):
        state = carry(outside(palace, node, bearing), (0, 1, 10))
        ticks = (1050, 1210, 1420, 1880)
        yield (f"wrong-{node}", state, script(((165, 106), 72, 1, 75, 77, 30), ticks, 120),
               ticks, expected, 0, (pc,))


def endings(palace):
    # World node 86 facing the portal, before the decision. Compare the
    # three conditions tested by 41DF34 separately and the 41DFD8 drop.
    box = (0, 187, 5)
    amulet = (9, 219, 1)
    ticks = (1010, 1285, 1455, 1625, 1795, 1965, 2135, 2645)
    for label, flags, items, pc, expected in (
        ("both", 0x102, (box, amulet), 0x41DF70, "29238c7513f718660d722018"),
        ("no-flag", 2, (box, amulet), 0x41DF94, "7a16767e6dc02db68ea486d3"),
        ("no-amulet", 0x102, (box,), 0x41DF94, "663278a46331f5e38bb46236"),
        ("no-box", 0x102, (amulet,), 0x41DFAB, "b2e9879f469d5c61e026d993"),
    ):
        yield (label, carry(outside(palace, 86, 4, flags), *items),
               script([72] + [1] * 8, ticks, 170), ticks, expected, 0, (pc,))
    ready = carry(outside(palace, 86, 4, 0x102), box, amulet)
    ticks = (1010, 1275, 1435, 1595, 2235)
    yield ("drop", ready, script([(151, 108)] + [1] * 6, ticks, 160), ticks,
           "c7067697dd1d477658a5b805", 0, (0x41DFF8, 0x41DF03))
    # Without Esc, the second failure animation must run before the title.
    ticks = (1350, 2150, 3380, 4600, 6050, 7650, 9530, 11200)
    yield ("full-drop", ready, script([(151, 108)], ticks), ticks,
           "0f3cd8cf6f5394f92d6b8251", 0, (0x41DF1B, 0x41DF25))
    ticks = (1400, 3000, 4600, 6000, 8100, 11000, 13500, 17500, 20000)
    yield ("credits", ready, script([72], ticks), ticks, "2e81f855138f366850f08a32",
           0, (0x41DE10, 0x42297C))

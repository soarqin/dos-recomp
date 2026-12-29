"""Exercise the original front end, production queues and campaign transitions."""

import shutil
import struct

from common import replay
from .smoke import LOAD, SKIP, battle, events, frame

MENU = "ac650a00c7c8756cdabb2950a29e81338a62424836e7cb94ba702f525d825075"


def play(exe, run, name, actions, *, slot=0, funds=None, outcome=None, prefix=""):
    if slot:
        saved = run / f"level-{slot:02}"
        for f in ("game0.sav", "save.lst", "KKND.SVE"):
            shutil.copyfile(saved / f, run / f)
        actions = (*LOAD, *actions)
    if funds is not None:
        # The save starts with the local faction and seven balances. Change
        # only the human player's balance in the isolated copy of the slot.
        with (run / "game0.sav").open("r+b") as f:
            side, = struct.unpack("<I", f.read(4))
            if side != 1:
                raise AssertionError("Expected Survivors")
            f.seek(4 + 4 * side)
            f.write(struct.pack("<I", funds))
    if outcome:
        prepare_outcome(run / "game0.sav", outcome)
    if name != "intro":
        actions = (*SKIP, *actions)
    trace = replay.replay(exe, run, prefix + events(*actions), special=bool(outcome), timeout=150)
    archive = run / name
    archive.mkdir(exist_ok=True)
    for f in ("trace.txt", "replay.txt"):
        shutil.copyfile(run / f, archive / f)
    if slot:
        shutil.copyfile(run / "game0.sav", archive / "game0.sav")
    for t in actions:
        if isinstance(t, int) and f"{t} f pc=" in trace:
            shutil.copyfile(run / f"frame{t}.bmp", archive / f"frame{t}.bmp")
    print(f"Checked {name} at {archive}", flush=True)
    return trace


def prepare_outcome(path, outcome):
    # Rebuild both the ID list and the matching length-prefixed records.
    # The loader at 411219 first consumes the camera and oil fields, then
    # the IDs (ending at -1), the allocation size and one record per ID.
    data = path.read_bytes()
    side, = struct.unpack_from("<I", data)
    oil_size, = struct.unpack_from("<I", data, 236)
    start = pos = 240 + oil_size
    ids = []
    while True:
        number, = struct.unpack_from("<i", data, pos)
        pos += 4
        if number == -1:
            break
        ids.append(number)
    header = data[pos - 4:pos + 4]
    pos += 4
    keep, records = [], []
    for number in ids:
        size, = struct.unpack_from("<I", data, pos)
        owner, = struct.unpack_from("<I", data, pos + 4 + 10 * 4)
        saved_id, = struct.unpack_from("<I", data, pos + 4 + 93 * 4)
        if size < 94 * 4 or pos + 4 + size > len(data) or saved_id != number:
            raise AssertionError(f"Unexpected unit record {number}")
        if not owner or (side == owner) == (outcome == "win"):
            keep.append(number)
            records.append(data[pos:pos + 4 + size])
        pos += 4 + size
    if not 0 < len(keep) < len(ids):
        raise AssertionError("Expected both sides in the original save")
    path.write_bytes(data[:start] + struct.pack(f"<{len(keep)}I", *keep) + header
                     + b"".join(records) + data[pos:])


def ending(exe, run, level, movie, credits):
    trace = play(exe, run, f"ending-{level}", (1700, 2350, 3080, 4250, 5980),
                 slot=level, outcome="win")
    battle(trace, 0, 5980)
    frame(run, 2350, movie)
    frame(run, 5980, credits)


def production(exe, run):
    # Survivors 15 has a barracks, vehicles and a construction menu.
    orders = ((1900, 620, 210), (2020, 591, 210), (2140, 340, 230), 2250,
              (2350, 621, 141), (2450, 590, 142), (2550, 590, 142),
              (2670, 620, 179), (2760, 590, 179), 2880, (2980, 420, 70), 3100, 4300)
    trace = play(exe, run, "factory", orders, slot=16)
    battle(trace, 16, 4300)
    frame(run, 4300, "023abd68a218b7893428b5a46cacdc1f70924593baff043c23f2af0e41b53295")
    trace = play(exe, run, "shortage", ((1810, 620, 16), *orders), slot=16, funds=30)
    battle(trace, 16, 4300)
    frame(run, 4300, "62d7ba7e195b7b4905ca98707e558173bc6a35511b52f3b2c9525bda006dc814")
    # A rifleman costs 50. Construction consumes the available money over time.
    for cash, digest in (
        (0, "87e26013b108e70fd150d99339b75fa9cf3ee16e3d4af5aef38c255e03d5c80a"),
        (49, "347eab16b3eacec20d10349c17463f971180403323393f0acc7beff18ae5ab7f"),
        (50, "f333e56ac9524208402a68b08d73a565bbacc300dfdb7f22e618da572a32c9f4"),
        (51, "9d64abba0ebdf76723ce9a521d9e9d48c38989e38687fae6254cc3a6c8a152fc"),
    ):
        trace = play(exe, run, f"infantry-{cash}", (
            (1760, 620, 16), 1880, (1900, 621, 141), (2050, 590, 142), 2300, 3000, 3800,
        ), slot=16, funds=cash)
        battle(trace, 16, 3800)
        for tick, value in ((1880, cash), (3800, max(0, cash - 50))):
            if not any(line.startswith(f"{tick} f ") and line.endswith(f" funds={value}")
                       for line in trace.splitlines()):
                raise AssertionError(trace)
        frame(run, 3000, digest)


def check(exe, run, group):
    # Each group owns a private game directory and its own set of slot files.
    if group == 2:
        play(exe, run, "intro", (480, 1200, 3560, 8200, 10500))
        frame(run, 10500, MENU)
        play(exe, run, "reload", (
            (1750, 620, 80), (1940, 320, 130), 2100, (2220, 292, 230), 2500, 2800, 3100,
        ), slot=2)
        frame(run, 3100, "2cfdee3f090b01b5a26da090555b62cdeb2a73d4bf8a7701bcc7750cb095da7f")
        play(exe, run, "return", (
            (1800, 623, 80), (1970, 333, 223), 2260, (2400, 278, 194), (2550, 28),
            2760, (3000, 1), 3310,
        ), slot=2)
        frame(run, 3310, MENU)
        play(exe, run, "settings", (
            (1800, 622, 79), (2020, 324, 104), (2200, 290, 116), (2330, 275, 164),
            (2450, 312, 215), 2570, (2630, 175, 230), 2800, (2900, 328, 202), 3350,
            (3450, 280, 198), 3680, 3930, (4000, 1), 4350,
        ), slot=17)
        frame(run, 3680, "11d82ed5de789c3bc8992a4ef5ce06be038596f2642789c7895264f2df72efa4")
        play(exe, run, "blocked-site", (
            (1830, 620, 208), (1980, 593, 241), (2110, 280, 250), 2340, (2420, 620, 208, 2),
            (2550, 408, 78), (2700, 408, 78), 2850, (3000, 620, 144), (3100, 586, 138),
            (3260, 586, 138, 2), (3390, 586, 138, 2), 3750, 4300,
        ), slot=14)
        frame(run, 2340, "c0f185843292385e5fcd360a03cbf1f0bb62acd5b961e03d700990400c7c0a19")
    elif group == 3:
        play(exe, run, "multiplayer-menu", (
            (870, 322, 354), 1040, (1130, 330, 280), 1270, (1460, 1), 1600,
        ))
        frame(run, 1040, "1001d1f1400acf1ff7ab8adae98ee707605bb9a3d067c759a66068f5a00c56a1")
        play(exe, run, "unit-stats", (850,), prefix="s\n")
        frame(run, 850, "9571332b1ac5dd5a6e75c0d0af5ed8929118b45cc58f7f7b6e0d2a340d4d0d6e")
        play(exe, run, "new-evolved", (
            (870, 315, 264), (1060, 473, 210), 1220, (1310, 1), 1650, (1800, 621, 78),
            (1960, 323, 201), 2200, (2360, 280, 192), 2580, 2910,
        ))
        frame(run, 1650, "887093f2eb2045ede06ef7bf36c4148edb6fb17547ca4e177926a0e5349201f6")
        play(exe, run, "evolved-base", (
            (1900, 620, 210), (2020, 591, 210), (2140, 318, 347), 2250,
            (2350, 621, 141), (2450, 590, 142), (2550, 590, 142), (2670, 620, 179),
            (2760, 590, 179), 2880, (2980, 420, 70), 3100, 4550,
        ), slot=30)
        frame(run, 2250, "fe858d3e42e5d9413b4d8062370bf03676598c5798d8fbc172015f0323069da2")
        for level in (24, 3):
            trace = play(exe, run, f"objectives-{level}", (1700, 1990, 2250, 2880),
                         slot=level, outcome="win")
            if f"level={25 if level == 24 else 3} funds=" not in trace.splitlines()[-3]:
                raise AssertionError(trace)
        trace = play(exe, run, "quit", ((870, 322, 386), 1040))
        if "exit 0 tick 929" not in trace:
            raise AssertionError(trace)
    else:
        production(exe, run)
        play(exe, run, "crossfire", (
            (1860, 32), (1940, 30), (2000, 310, 170), (2100, 489, 280),
            2350, 3500, 5500, 8000,
        ), slot=13)
        frame(run, 3500, "014e3da1bd360527eaba579cfbee670a6e837ccf0a021efa87a5049bcc5ef7e9")
        play(exe, run, "info", (
            (1800, 621, 16), (1930, 440, 68), (2070, 557, 194), (2200, 552, 329),
            2450, (2550, 620, 106), (2680, 592, 145), (2800, 450, 65), (3000, 1), 3300,
        ), slot=16)
        frame(run, 3300, "c682f2ecfaa1d9cfc867660be4c0c1f904a5d0c0fd95c17ff9a178742df0cf60")
        trace = play(exe, run, "advance", (1700, 1990, 2250, 2880), slot=7, outcome="win")
        if "level=8 funds=" not in trace.splitlines()[-3]:
            raise AssertionError(trace)
        ending(exe, run, 16, "3dfc93ecaea6d5d44bd801b24c94d5be9a2c6f79d71c596bd39cb1d3ff8e3110",
               "fb38ceeced4a5b2d06464bbe02115011d3a39534641dca8b4b8d1b1238b2aa31")

        play(exe, run, "defeat", (1550, 1740, 2050, 2250, 2630, 3000), slot=31, outcome="lose")
        frame(run, 1740, "155f927723fbf21698cf8419cc803641aa45041f8c3f454d40f2a6f63c7786e6")
        ending(exe, run, 31, "84081fea28e3552243fc86a6d5acf70b01ebdc466979396521f3c70543c1b0ba",
               "655cb7c8cd2c34b85588ab00d8d2abf0da6dd4f454bf572eee661962cd13a40c")

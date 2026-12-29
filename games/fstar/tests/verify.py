"""Exercise the original menus, including save creation and a new process."""

import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay

from .smoke import LOAD, TITLE, check as smoke, click, key, play, prepare

SLOT = LOAD + key(12700)
CITY = "6d4805bd84ea4a91"


def round_trip(exe, game, work):
    run = prepare(game, work)
    save = click(15500, 509, 446) + key(16600, 80) + key(16800)
    leave = click(18100, 609, 442) + key(18900, 80) + key(19300) + "".join(
        key(t, 1) for t in range(27500, 42500, 1400)
    )
    trace = play(exe, run, SLOT + save + leave, {
        12500: "33ff79acb6f73544",  # Chengdu save
        15000: CITY,
        16500: "cac5f574520f6353",
        17600: "a4e7bcca17f7ccc2",
        27000: "70d3d71d2319e8dd",  # Author's afterword
    })
    assert "exit 2 status 00" in trace and "exit 3 status 03" in trace, trace[-500:]
    files = ("", ".STA", ".LST", ".QUE", ".DIR")
    for suffix in files:
        assert f"wb+ GAMESAVE/B{suffix} " in trace
        original = (game / "GAMESAVE" / ("A" + suffix)).read_bytes()
        saved = (run / "GAMESAVE" / ("B" + suffix)).read_bytes()
        if suffix == ".STA":
            # The game normalizes an unused record. Compare the player name,
            # attributes, current date and remaining schedule.
            assert saved.splitlines()[0] == original.splitlines()[0]
            assert saved.splitlines()[109:] == original.splitlines()[109:]
        else:
            assert saved == original
    handoff = (run / "FSTAR.INI").read_bytes()
    trace = play(exe, run, LOAD + key(12700, 80) + key(12900), {15500: CITY})
    for suffix in files:
        assert f"rb GAMESAVE/B{suffix} " in trace
    return handoff


def new_game(exe, run):
    # Enter li, select candidate 1, type 01/01 and choose Beijing.
    events = TITLE + key(11800) + key(12500, 38) + key(12700, 23) + key(12900, 2) + key(13400)
    events += key(14500, 11) + key(14700, 2) + key(14800, 53) + key(14900, 11) + key(15100, 2)
    events += key(15400) + key(16900, 80) + key(17200) + key(18000)
    trace = play(exe, run, events, {
        12800: "b1285b1f3702c626",
        16700: "33ed44e1e50f50e2",
        17600: "48efeff77c755e8c",
        20500: "b39d64a6c1614ff3",
    })
    assert "rb GAMEDATA/NEW.STA " in trace and "frame 20500 module 2" in trace


def route(x, y, down=0):
    move = "".join(key(16500 + 200*i, 80) for i in range(down))
    return click(15500, x, y) + move + key(16500 + 200*down)


def keys(start, stop, interval):
    return "".join(key(t) for t in range(start, stop, interval))


def season(x, y):
    # Five weekdays of activity, followed by the coach and lineup dialogs.
    return SLOT + "".join(click(t, x, y) + key(t + 540) for t in range(15500, 38500, 1600))


def scenarios():
    yield season(295, 29) + keys(45000, 218000, 2300), {
        45000: "1e98664accb4599f", 182000: "c747eb9ba3340c20",
    }
    yield season(429, 92) + keys(40000, 204000, 1400), {
        45000: "f98b37ccb6614530", 182000: "8c59c63f2c1d08da",
    }
    choices = "".join(key(t, 80 if (t // 1300) % 3 == 0 else 28) for t in range(42000, 211000, 1300))
    yield season(80, 251) + choices, {182000: "afee0d2dffa2eb55", 222000: "8ccdefed45cc56f2"}
    for x, y, digest in (
        (516, 344, "9439dfef13526386"),  # Weekly schedule
        (560, 345, "6abb3e36a3ffd21a"),  # Diary
        (506, 395, "8a5664e1897f2d98"),  # Player file
        (558, 393, "57de3b752bc50dbf"),  # Help
        (610, 393, "ab3c2b2e4b97b38f"),  # Mixer
        (168, 27, "2da1b8be6cb95b16"),   # Hospital
        (402, 276, "3ffc7f3bfdc1b542"),  # Bank
        (604, 345, "962c57ddaa535da4"),  # Standings
    ):
        yield SLOT + route(x, y), {19800 if x in (168, 402, 604) else 17800: digest}
    for x, y, digest in (
        (299, 319, "c754f6f66617a736"),  # Shop
        (57, 53, "8ac297d35674ad9d"),    # Restaurant
        (455, 280, "6906e6998bfe6516"),  # Post office
        (135, 173, "1807720342e59a7c"),  # Hotel
        (156, 263, "5c2571561d4959ff"),  # Cinema
    ):
        yield SLOT + route(x, y) + keys(18000, 27500, 550), {28400: digest}
    yield SLOT + route(250, 101, 2) + keys(18000, 27500, 550), {28400: "756197c8ef68ab8e"}
    yield SLOT + route(250, 101) + key(17800), {19800: "a137fdad769e0129"}
    yield SLOT + route(362, 220) + key(16800) + keys(18000, 27500, 550), {28400: "f0c3dabf4ef97d15"}
    yield SLOT + click(15500, 431, 34) + key(16500, 80) + key(16900) + keys(18000, 27500, 550), {
        28400: "89c26410ad655704",
    }

    # Alternate menu choices, school results and the football quiz.
    for x, y, down, digest in (
        (364, 131, 0, "aca4e69c2ffb9f5f"),
        (247, 102, 4, "4e92e18d00dad063"),
        (241, 102, 5, "4a27058c79f55647"),
        (245, 103, 6, "44d1de1bcdef8e99"),
        (81, 253, 1, "8b2b999155836862"),
        (81, 253, 2, "59b5e04acbb256dc"),
        (292, 33, 1, "359e6bc87ef87a09"),
        (295, 324, 1, "7cbf906cf7122f98"),
        (451, 277, 1, "71942c6b4e19af86"),
        (425, 92, 2, "36286e8978113c9a"),
    ):
        yield SLOT + route(x, y, down) + keys(18800, 28700, 790), {21100: digest}
    for events, digest in (
        (click(15500, 180, 151), "d40586a418580314"),
        (key(15500, 57) + key(16600, 81) + key(17100, 80), "155b1c3eaa2a732d"),
        (click(15500, 166, 27) + key(16200, 80), "221226077807de87"),
        (key(15500, 2) + key(16500) + key(17000, 80) + key(17300, 80) +
         key(17600) + click(18200, 390, 287), "2c81e59b0336718b"),
    ):
        yield SLOT + events + keys(18800, 31900, 740), {18100: digest}


def extended():
    # Change the match speed and issue direction and space inputs before
    # the action menu. Keep these long variants in the coverage pass.
    events = season(80, 251) + click(40500, 540, 445)
    events += "".join(click(t, 210, 140) + key(t + 300, 72) + key(t + 500, 57)
                      for t in range(41200, 102000, 1800))
    yield events, {69000: "b19a395174d1eb74", 146000: "7fbf13086b0fde13"}
    events = season(295, 29) + click(40500, 540, 390)
    events += "".join(click(t, 588, 330) for t in range(41000, 44000, 300))
    yield events + keys(60000, 145000, 2500), {146000: "119d5d004cb6fec4"}

    school = click(15500, 250, 101) + key(16100, 80) + key(16300, 80) + key(16600, 80) + key(17000)
    library = click(15500, 425, 93) + key(16300, 80) + key(16600)
    yield SLOT + school + keys(17700, 34000, 550), {39500: "c2a73f2bb22fa030"}
    yield SLOT + library + keys(17700, 34000, 550), {39500: "35b1e7992934d4c8"}
    yield SLOT + route(432, 35), {17800: "fe868a6bf6d83f7c"}
    yield SLOT + key(15700, 1) + key(16500, 80) + key(16800) + key(26300, 1), {
        17600: "a10782ea3a14f57f", 27000: "471e893c8909116b",
    }
    # Exercise the amount box at the maximum wallet balance.
    amount = SLOT + click(15500, 396, 280) + key(16300, 80) + keys(18800, 20300, 740)
    yield amount + click(21500, 269, 161) + click(22900, 349, 241), {23700: "8dd407cd86e22809"}
    yield amount + keys(21020, 31900, 740), {23300: "179302b053a0acd4", 33000: "3b18f9ca727a9bdc"}


def calendar(exe, run, day, weekday, track, digest):
    # The STA is a CRLF text stream. Match its date and weekday to the
    # eight-byte display date in the binary slot header.
    folder = run / "GAMESAVE"
    lines = (folder / "A.STA").read_bytes().splitlines(keepends=True)
    assert lines[152:154] == [b"19960805\r\n", b"1\r\n"]
    if day:
        lines[152:154] = [f"{day}\r\n".encode(), f"{weekday}\r\n".encode()]
        header = (folder / "A").read_bytes()
        label = f"{day[2:4]}.{day[4:6]}.{day[6:]}"
        (folder / "A").write_bytes(header[:4] + label.encode() + header[12:])
    else:
        lines[121] = b"19820806\r\n"
    (folder / "A.STA").write_bytes(b"".join(lines))
    events = SLOT + click(15500, 295, 29) + key(16400) + keys(17600, 23500, 650)
    trace = play(exe, run, events, {25000: digest})
    assert track in trace


def second_map(exe, run, events, frames):
    # The long at 4700:0CFF selects the two location tables at 077F:07F3.
    # Keep the original player, date, team and schedule for both maps.
    sta = run / "GAMESAVE/A.STA"
    lines = sta.read_bytes().splitlines(keepends=True)
    assert lines[214] == b"1\r\n"
    lines[214] = b"0\r\n"
    sta.write_bytes(b"".join(lines))
    trace = play(exe, run, events, frames)
    assert "rb GAMEBMP/FSTAR2.GMP " in trace


def professional():
    yield season(62, 260) + keys(40000, 97000, 1200), {65800: "6992298bc82ddef9"}
    for x, y, digest in (
        (244, 100, "6daf6398516a6b36"),  # Club
        (158, 334, "529c7fe601c84039"),  # Airport
        (296, 323, "103a74ea37264cf8"),  # Shop
        (398, 283, "e1c93d193d0e98fe"),  # Bank
        (342, 206, "a99c036cf054241e"),  # Gifts
        (169, 254, "fca1124ac650a80a"),  # Travel
        (250, 194, "1e3b0c3908063bd4"),  # Advertising
        (138, 169, "e1f66aab397376a5"),  # Hotel
        (55, 49, "045ab597191e7753"),    # Bar
        (418, 91, "8cd64c52b42f200f"),   # Library
        (422, 35, "0f9ac472cfa75a35"),   # Resort
        (166, 27, "c2e945c77068b0b9"),   # Hospital
        (447, 272, "34681e26a1037604"),  # Agency
    ):
        yield SLOT + click(15500, x, y) + keys(16500, 24400, 700), {16100: digest}
    for events, digest in (
        (click(15500, 431, 258) + key(16200, 80) + key(16600, 80), "06015c4993b7eca8"),
        (click(15500, 250, 194) + key(16200, 80), "63abe43a46dd447f"),
        (click(15500, 158, 334) + key(16200, 80) + key(16500, 80), "d5dce3b6298a1a8c"),
    ):
        yield SLOT + events + keys(18800, 31900, 740), {18100: digest}


def deposit(exe, run, cash):
    # Attempt a 100 yuan deposit, then read the saved wallet and account.
    folder = run / "GAMESAVE"
    lines = (folder / "A.STA").read_bytes().splitlines(keepends=True)
    assert lines[126] == b"0\r\n"
    lines[125] = f"{cash}\r\n".encode()
    (folder / "A.STA").write_bytes(b"".join(lines))
    events = SLOT + click(15500, 396, 280) + key(16300, 80) + keys(18800, 20300, 740)
    events += click(21500, 309, 184) + click(22900, 349, 241) + key(24100, 1)
    events += click(25300, 509, 446) + key(26400, 80) + key(26600)
    # The STA is written before the other files. Wait for the map to
    # return so that the list and directory are complete on cold restart.
    trace = play(exe, run, events, {
        23700: "512e53a2f16c7bfb" if cash < 100 else "64936d9ac818c5c2",
        28600: "ed97c6b5167d079d" if cash < 100 else "70960886f118189d",
    })
    assert "wb+ GAMESAVE/B.DIR " in trace
    amount = 100 if cash >= 100 else 0
    saved = (folder / "B.STA").read_bytes().splitlines()
    assert list(map(int, saved[125:127])) == [cash - amount, amount]
    balances = {99: "867ae2478cef7f40", 100: "1aa6a9528dda9492", 101: "2d178caa4ad2cd12"}
    reload_b = LOAD + key(12700, 80) + key(12900) + click(15700, 506, 395)
    trace = play(exe, run, reload_b, {17000: balances[cash]})
    assert "rb GAMESAVE/B.DIR " in trace


def ending(exe, run, handoff, choice, first, second):
    payload = bytearray(handoff)
    assert len(payload) == 23 and payload[:4] == struct.pack("<I", 911204)
    struct.pack_into("<HHH", payload, 4, choice, first, second)
    (run / "FSTAR.INI").write_bytes(payload)
    events = "0 e 0 0 3\n" + keys(8800, 41000, 1000) + "42200 f 0 0 42\n"
    trace = replay.replay(exe, run, events, special=True)
    assert f"rb GAMEBMP/over{choice}.gmp " in trace
    assert "rb GAMEBMP/p1.gmp " in trace and "exit 3 status 03" in trace


def check(exe, game, work):
    smoke(exe, game, work)
    handoff = round_trip(exe, game, work)
    new_game(exe, prepare(game, work))
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(play, exe, prepare(game, work), events, frames)
                for events, frames in scenarios()]
        for args in (
            (None, None, "BIRTH.MID", "1c2f5634e038f3e5"),
            ("19961224", 2, "CHRIST.MID", "fa803727ba565834"),
            ("19961231", 2, "NEWYEAR.MID", "186399bded022498"),
            ("20001231", 7, "NEWYEAR.MID", "930c2f190d41be00"),
            ("19960830", 5, "MATCH.GMP", "4fddb534447163f2"),
        ):
            jobs.append(pool.submit(calendar, exe, prepare(game, work), *args))
        if replay.coverage_dir:
            for events, frames in extended():
                jobs.append(pool.submit(play, exe, prepare(game, work), events, frames))
        for cash in (99, 100, 101):
            jobs.append(pool.submit(deposit, exe, prepare(game, work), cash))
        if replay.coverage_dir:
            jobs.append(pool.submit(play, exe, prepare(game, work), "", {
                65800: "9ef7dc448a8d59df", 101000: "9d1f06c002edb08c",
            }))
        for events, frames in professional():
            jobs.append(pool.submit(second_map, exe, prepare(game, work), events, frames))
        if replay.coverage_dir:
            for args in ((1, 201, 100), (2, 100, 201), (3, 199, 199), (4, 200, 200)):
                jobs.append(pool.submit(ending, exe, prepare(game, work), handoff, *args))
        for job in jobs:
            job.result()

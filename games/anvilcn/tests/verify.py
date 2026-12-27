"""Menu-loaded saves, palace exploration and x86 comparisons."""

import subprocess

from common import replay
from . import campaign, paths, smoke
from .smoke import LOAD, events, frame


def route(actions, spacing=125):
    for i, action in enumerate(actions):
        tick = 1050 + i * spacing
        if action is None:
            continue
        if isinstance(action, int):
            yield tick, action
        else:
            yield tick, *action


def restore(slot):
    return (*LOAD[:3], (745, 105, 121 + 17 * slot), LOAD[3])


def check_media(exe, work):
    run = replay.directory(work, "invalid-disc-")
    binary = replay.stage_binary(exe, run)
    (run / "replay.txt").write_text("1 q\n", encoding="ascii")
    (run / "CD").mkdir()
    for missing in (True, False):
        if not missing:
            (run / "CD/AOD.iso").write_bytes(bytes(32768))
        result = subprocess.run([binary, "--replay"], cwd=work, capture_output=True, timeout=10)
        if result.returncode != 1 or b"Cannot mount CD/AOD.iso" not in result.stderr:
            raise AssertionError(result)


def characters(exe, run):
    # Watch the entire CD introduction before repeating with Esc.
    new_game = (*smoke.SKIP, (600, 286, 52))
    replay.replay(exe, run, events(*new_game, 3500, 12500, 19000, 26000), timeout=150)
    frame(run, 19000, "9c5461049ed68d5a825803243ff40d1c45388c2ee1a63f784a25472932b23869")
    frame(run, 26000, "cbe50fd1dc62bec5c84968c4a73078270a7279497784e06c80a12cef5ac0c241")

    # Allocate all ten free points, rename the first hero and inspect his sheet.
    points = [(2010 + i * 45, 236, 25 + 15 * (i % 4)) for i in range(10)]
    replay.replay(exe, run, events(
        *new_game, (820, 1), (1080, 34, 117), (1600, 140, 190), (1850, 230, 186),
        *points, 2500, (2560, 42, 188), 2780, (2850, 30), (2900, 28), 3070,
        (3150, 45, 186), 3450, 3850, (3900, 46), 4070,
    ))
    frame(run, 2500, "8dd7bf42d315b9c6301301042b93722ecfa46b920aaba903ebc4e01e68f3940b")
    frame(run, 4070, "098f786db257d69199ec24e24fa2df732a476a22cbda5b03e62e583378c6ebac")

    # The remaining portraits have different speech and animation lengths.
    for x, expected in (
        (88, "be033d01acaaa7635a2acbbb7e6d5ee0dd07a063d0f37576726dd537b845f14b"),
        (222, "26ad4a145ab1ef0c44bbb0a9ca9e147018d10e263de8082e0a2f005dbce66bc8"),
        (270, "9eb7ea4891a9f0fef6231e329f8aa8893b70b8b78d49d34f86caec61e0e2c852"),
    ):
        start = (*new_game, (835, 1), (1070, x, 108), (1630, 40, 189), (3200, 46), 3340)
        if x == 270:
            # Switch to subtitles, scroll past the first five slots and save.
            replay.replay(exe, run, events(
                *start, (3500, 261, 167), (3750, 158, 187), (3920, 158, 173), 4000,
                (4100, 1), (4320, 261, 185), (4530, 28, 169), (4690, 28, 169),
                (5000, 117, 186), (5150, 41, 65), (5300, 44), (5400, 28), 5580,
            ))
            frame(run, 4000, "f044f14df87aded8218d56b14ec9574918636db9f19a21d5d51c858dd62e91da")
        else:
            replay.replay(exe, run, events(*start, (3500, 261, 143), 3620))
        frame(run, 3340, expected)
    if not (run / "SAVES/save06.dat").read_bytes().startswith(b"z\0"):
        raise AssertionError("Scrolled save slot")
    replay.replay(exe, run, events(
        *LOAD[:3], (750, 28, 169), (890, 28, 169), (1040, 105, 186),
        (1240, 285, 66), (1540, 46), 1690,
    ))
    frame(run, 1690, "36de23c2e100c6460c7629431440a47db39fd9e92ff34cb4e7d27fc539d0cb71")


def check(exe, game, work):
    check_media(exe, work)
    run = smoke.check(exe, game, work)
    # Turn to the chest, pick up the potion and plant and put both in the pack.
    bag = (77, 77, (158, 145), 34, 46, (138, 36), 1, 34, 46, (164, 36))
    replay.replay(exe, run, events(*LOAD, *route(bag, 175), 2770, (2860, 1), 3000))
    frame(run, 2770, "d2970193387fa2b2126ad1a5613c3d9761bfa0e45becbdfa8fdef7ef3cd68c46")

    # Help, character sheet, map filters and options.
    menus = (59, 46, (154, 104), (173, 104), (196, 105), (216, 104), (236, 104),
             (288, 59), (288, 91), 1, 30, (260, 67), (260, 82), (260, 99),
             (296, 150), (296, 168), (260, 171), 61)
    replay.replay(exe, run, events(*LOAD, *route(menus, 180), 4250))
    frame(run, 4250, "ef951bb726064b4d067919ea0c68e1bccd94e46fa98ac92c7b0a6d711c3e2d9f")

    # P operates the wall switch to the right of the starting door.
    gate = (72, 77, 72, 75, 25, 75, 72, 77, 72, 72, 72)
    replay.replay(exe, run, events(*LOAD, *route((*gate, (160, 115))), 2520, 4100))
    frame(run, 4100, "821f7013972b345c2d9eb1842756289c38eba9b6c43b24896cc56f6cec09b0ac")
    stairs = (*gate, 77, *([72] * 6), 77, 72, 72, 72, 77, *([72] * 5), 77, *([72] * 4))
    replay.replay(exe, run, events(
        *LOAD, *route(stairs), 5145, (5310, 60), (5510, 130, 138),
        (5580, 42, 65), (5650, 48), (5710, 28), 5830,
    ))
    if not (run / "SAVES/save01.dat").read_bytes().startswith(b"b\0"):
        raise AssertionError("First staircase save")
    frame(run, 5145, "fae18dba690bd62e8793ade34bb6040b5a8ed1e95b865098ecc285d1768c250b")
    court = (77, *([72] * 7), 77, *([72] * 6), 75, *([72] * 10),
             75, 25, 77, 72, 75, *([72] * 10))
    replay.replay(exe, run, events(
        *restore(1), *route(court), 6190, (6310, 60), (6510, 130, 155),
        (6580, 42, 65), (6650, 46), (6710, 28), 6850,
    ))
    if not (run / "SAVES/save02.dat").read_bytes().startswith(b"c\0"):
        raise AssertionError("Palace guard save")
    frame(run, 6190, "971238c8b9f2b273bd6e9f979520262f4c57dca3b70f8bb431e4825489637463")
    replay.replay(exe, run, events(*restore(2), 980, (1050, 30), 1210))
    frame(run, 1210, "34e49488e32c63e33bcb2d65db24493e35e468fb0aec4ca0f302a846852ee5b3")
    # From the guard hall to the last palace guard and down to map 1.
    east = (72, 77, *([72] * 4), 77, *([72] * 4), 75, *([72] * 5),
            75, 25, None, None, 77, 72, 72, 72, 75, *([72] * 4))
    replay.replay(exe, run, events(
        *restore(2), *route(east, 145), 5370, (5750, 60), (5950, 130, 172),
        (6020, 42, 65), (6090, 32), (6140, 28), 6300,
    ))
    frame(run, 5370, "5fc9d0a794bd0a1afa586245f85a8785892cb76d0b07592dd2595bdc5d40f975")
    if not (run / "SAVES/save03.dat").read_bytes().startswith(b"d\0"):
        raise AssertionError("Third staircase save")
    replay.replay(exe, run, events(
        *restore(3), *route((75, 72, 72, 72, 72, 72, 75), 140), 2000, (2190, 60),
        (2390, 130, 188), (2470, 42, 65), (2550, 18), (2600, 28), 2760,
    ))
    frame(run, 2000, "d4e385ecd43dbb1896dd946f02f571339d10c8921ae214a1f5c78f5439df95af")
    record = (run / "SAVES/save04.dat").read_bytes()
    if not record.startswith(b"e\0") or len(record) != 38672:
        raise AssertionError("Two-map save")
    smith = (72, 72, 72, 72, 72, 75, 72, (160, 90), (296, 42))
    trace = replay.replay(exe, run, events(*restore(4), *route(smith, 150), 2370, 3300))
    frame(run, 2370, "c5fad9aa4025d348230eb34dc696daf3a2da1018c0741bb48f50b305bb88abf0")
    if "pcm=0 " in trace:
        raise AssertionError("Silent greeting")
    cells = (72, 72, 72, 72, 77, 25, None, None, 77, 72, 75, *([72] * 5),
             75, 72, 72, 77, (155, 164), 34, 46, (155, 75), 1, 34, 30)
    replay.replay(exe, run, events(*restore(4), *route(cells, 150), 5070))
    frame(run, 5070, "22f92479206d40c6b4a780e5e04d17f9f64b85f4129ca3fa3601bc543256d71e")
    replay.replay(exe, run, events(
        *restore(4), *route((75, 72, 72, 72, 72, 72, 72, 30), 155), 2260,
    ))
    frame(run, 2260, "2d60443a885173e8e2fc6325abaa5b3dcc9c959f775aa2df5231cc960cbf7703")
    for i, size in enumerate((10813, 7744)):
        if (run / f"WORK/LEV.{i:03}").stat().st_size != size:
            raise AssertionError(f"Restore of map {i}")
    characters(exe, run)
    trace = replay.replay(exe, run, events(*smoke.SKIP, (600, 286, 153), 1000))
    if "exit 0 tick 608" not in trace:
        raise AssertionError("Return to DOS failed")
    campaign.check(exe, run)
    if replay.coverage_dir:
        return paths.check(exe, game, replay.coverage_dir)

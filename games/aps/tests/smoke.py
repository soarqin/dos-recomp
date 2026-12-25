"""Start a colony, save, exit via the menu and load it in a new process."""

import hashlib
import re
import shutil
from struct import pack

from common import replay
from ..generate import package_assets


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+3} m {x} {y} {button}\n{t+9} m {x} {y} 0\n"


def key(t, scan):
    return f"{t} k {scan} 1\n{t+4} k {scan} 0\n"


def digest(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"{path.name}: {actual} != {expected}")


def menu():
    return click(560, 84, 99)


def load(slot=0):
    return menu() + click(1180, 110, 183) + click(1370, 310, 154 + slot * 19)


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    # Do not depend on the user's leaderboard or in-game options.
    shutil.copyfile(run / "LIST.BIN", run / "LIST.SET")
    (run / "GAME.SET").write_bytes(pack("<10H", 4, 4, 3, 0, 0, 672, 1, 0, 36, 4))
    start = menu() + "1150 f\n" + click(1180, 110, 133) + key(1240, 28)
    briefing = "".join(click(t, 233, 222) for t in (1560, 1750, 2020))
    settle = click(2100, 280, 240) + click(2480, 230, 346) + "2650 f\n"
    save = click(2720, 64, 466) + click(2900, 85, 108)
    leave = click(3020, 110, 466) + click(3210, 152, 290) + click(3600, 110, 330)
    # The DOS program returns 1 after the user selects Exit.
    trace = replay.replay(exe, run, start + briefing + settle + save + leave + "4000 q\n",
                          expected_exit=1)
    if "exit 1 tick" not in trace or not re.search(r"peak=[1-9]\d* pcm=\d+ midi=[1-9]\d* songs=4", trace):
        raise AssertionError(trace)
    digest(run / "publisher.bmp", "450c271abbcdd3fd96279fc2f3fb79b571afd53ab0fcce9905218981b7f10f61")
    digest(run / "frame1150.bmp", "434b481598c5e8b817cbb410855cafb3fdbd351ecbe909598e7440c89a0332d4")
    digest(run / "frame2650.bmp", "5d1019e1692ae675c96847e6610503e39164d2bf9d9ea0e39cc570c423f52927")
    digest(run / "GAME0.SAV", "387e6a84314a93020cc91ef2278176cd4ae93444c9b62750703ac559903dee12")

    trace = replay.replay(exe, run, load() + "1800 f\n" + click(1860, 23, 404) + "2010 f\n2012 q\n")
    if "exit 0 tick 2012" not in trace:
        raise AssertionError(trace)
    digest(run / "frame1800.bmp", "12569759510e8e52fcd28e611ea9a1446f0148c7b09c9c7e83dbbf44727b3a0d")
    digest(run / "frame2010.bmp", "ae40985147b6e46c24c739471574a58d6e7efbf855fbfa8f779f77cc46e85099")
    print("Verified menu, music, landing, save, exit, cold load and construction panel")
    return run

"""Boot the program using a fresh, writable set of game resources."""

import hashlib
import re
import shutil

from common import replay


def prepare(game, run):
    for path in game.iterdir():
        name = path.name.upper()
        if name.startswith(("LEVEL_", "SAVE_")) or path.suffix.upper() in {
            ".15", ".SCN", ".FNT", ".DIC", ".PAK", ".BUH", ".JMC", ".HED", ".DAT", ".INI"
        } or name == "TEMP":
            shutil.copyfile(path, run / name)


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+3} m {x} {y} {button}\n{t+8} m {x} {y} 0\n"


def frame(run, tick, expected):
    path = run / ("publisher.bmp" if tick == 0 else f"frame{tick}.bmp")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"{path}: {actual} != {expected}")


def check(exe, game, work):
    run = replay.directory(work)
    prepare(game, run)
    events = ("300 f\n680 f\n" + click(700, 315, 221) + "1050 f\n"
              + click(1100, 220, 149) + "1330 f\n1350 q\n")
    log = replay.replay(exe, run, events)
    if "exit 0 tick 1350" not in log or not re.search(
        r"peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* songs=3 effects=2\b", log
    ):
        raise AssertionError(log)
    frame(run, 0, "450c271abbcdd3fd96279fc2f3fb79b571afd53ab0fcce9905218981b7f10f61")
    frame(run, 300, "fe4eda79bbf26c7afcb4d7c3adbcc9a9f66209d5f0fc28318dc76adf4a3480ff")
    frame(run, 680, "c39cd807e65d78abb7188850670c5b605321dcf28c16978933d0101ef53d6a23")
    frame(run, 1050, "d07a0fcf9d916ee6c79f7fa4878be04dcedcc2d4bf600b9825554bcbb28a62fa")
    frame(run, 1330, "db35d278c169b545281372abca84abac69648065eeab95290e1f9776bd78366c")
    print("Verified publisher, title, new game, character selection, music and effects")

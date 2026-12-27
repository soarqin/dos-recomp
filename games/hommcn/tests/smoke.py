"""Boot in a clean installation with only the ISO providing disc assets."""

import re
import shutil
from hashlib import sha256

from common.iso9660 import iso_file
from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for name in ("DATA", "MAPS"):
        shutil.copytree(game / name, run / name)
    (run / "GAMES").mkdir()
    (run / "CD").mkdir()
    shutil.copyfile(game / "CD/HEROES.iso", run / "CD/HEROES.iso")
    # Restore defaults even if the player has changed local options and scores.
    image = (run / "CD/HEROES.iso").read_bytes()
    for name in ("HEROES.CFG", "DATA/CAMPAIGN.HS", "DATA/STANDARD.HS"):
        (run / name).write_bytes(iso_file(image, f"HEROES/{name}"))
    return run


def events(*steps):
    # Skip both movies through their ordinary keyboard handlers.
    rows = ["190 k 1 1", "197 k 1 0", "270 k 1 1", "277 k 1 0"]
    for step in steps:
        if isinstance(step, int):
            rows.append(f"{step} f")
        elif len(step) == 2:
            tick, key = step
            rows.extend((f"{tick} k {key} 1", f"{tick+4} k {key} 0"))
        else:
            tick, x, y, *extra = step
            pressed, duration = extra or (1, 6)
            for delay, button in ((0, 0), (3, pressed), (3 + duration, 0)):
                rows.append(f"{tick+delay} m {x} {y} {button}")
    return "\n".join(rows) + "\n"


def frame(run, tick, digest):
    got = sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if got != digest:
        raise AssertionError(f"Frame {tick}: {got} != {digest}")


NEW = ((625, 490, 108), (710, 500, 105), (875, 375, 435))
LOAD = ((625, 490, 173), (710, 490, 108), (830, 463, 61), (910, 390, 306))
CHEST = ((1100, 175, 338), (1150, 175, 338), 1340)


def check(exe, game, work):
    run = prepare(game, work)
    # File menu, save as NEWGAME, acknowledge, reopen and confirm quit.
    trace = replay(exe, run, events(
        605, *NEW, 1050, (1110, 600, 375), (1180, 255, 144), (1270, 28), 1320,
        (1350, 28), (1420, 600, 380), (1490, 385, 143), (1560, 245, 218),
    ) + "2000 q\n")
    if ("exit 0 tick 1593" not in trace or "disc D: opens=6 bytes=4018580" not in trace
            or not re.search(r"audio peak=[1-9]\d* pcm=[1-9]\d*", trace)):
        raise AssertionError(trace)
    frame(run, 605, "e0057367760b08e5dfb20169e0b6520e9447aa53b2c12e27dcdd0c63004378c1")
    frame(run, 1050, "d7c171219266b046925abc44369e5c1e0ddc167e4ce46a617f6f7493aefdbbdc")
    frame(run, 1320, "3fbcca149e02f7b91eed27f0c9e83ce90b511ca5d07c109cbd2d770695f4c049")
    save = run / "GAMES/NEWGAME.GM1"
    saved = save.read_bytes()
    if len(saved) != 77663:
        raise AssertionError("Wrong scenario save length")
    trace = replay(exe, run, events(*LOAD, 1080, *CHEST) + "1350 q\n")
    if "exit 0 tick 1350" not in trace or save.read_bytes() != saved:
        raise AssertionError(trace)
    frame(run, 1080, "7448c62b24fd5c97eb891d720d94c197bda131b43cb9f61ed3e208b70a4ecd58")
    frame(run, 1340, "6faf630344fb47fe35e23369434654326e6ea4d324de575cbf795de83c8ec6ad")
    print("Verified CD reads, audio, new game, save, exit, cold load and treasure")
    return run

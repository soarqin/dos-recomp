"""Calendar saves, normal DOS exit and a menu load in a second process."""

from common import replay
from ..generate import package_assets
from .smoke import GARY, TITLE, click, frame, key

CALENDAR = TITLE + click(760, 153, 77) + click(980, 198, 64) + click(1110, 198, 64)
LOAD = CALENDAR + "1160 f\n" + click(1230, 78, 42)
SLEEP = click(1450, 61, 136) + click(1570, 61, 136)
BRIEFING = LOAD + SLEEP + click(2530, 150, 74) + click(2650, 160, 76)


def round_trip(exe, game, work, office):
    run = replay.directory(work, "calendar-")
    package_assets(game, run)
    save = (GARY + click(2440, 194, 49) + click(2550, 194, 49)
            + key(2650, 34) + key(2670, 30) + key(2690, 19) + key(2710, 21)
            + key(2730, 28) + click(2860, 295, 84) + click(2980, 295, 84)
            + "3100 f\n" + click(3160, 154, 96))
    trace = replay.replay(exe, run, save + "3400 q\n")
    if "exit 0 tick " not in trace or "3400 q" in trace:
        raise AssertionError("DOS exit did not complete")
    frame(run, 3100, "d8cdad1a944daaceaa11d20059fb7f0e921c1bdd3e1211c96145a6ec0aedcb37")
    slot = (run / "game0.sav").read_bytes()
    if slot[:6] != b"\0\0gary" or slot[6:] != office[6:]:
        raise AssertionError("Calendar record differs from the overnight save")
    replay.replay(exe, run, BRIEFING + "2740 f\n2800 q\n")
    frame(run, 1160, "f6225b85d645d30de6a6fd88ee11cbdc460c52b45d0e978fcdb3e2cc1b4a7ee0")
    frame(run, 2740, "c7dfc54446476efba053dabd4fd3eca2fc431c684bbaf202833e84c9af817586")
    print("Saved GARY, exited to DOS, reloaded from the calendar and reached the briefing")
    return slot

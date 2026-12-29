"""Follow the normal boot sequence and restore the supplied quick-start party."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def key(t, scan):
    return f"{t} k 0 0 {scan}\n{t + 55} k 0 0 {scan + 128}\n"


def click(t, x, y, button=1):
    return (f"{t} m {x} {y} 0\n{t + 45} m {x} {y} {button}\n"
            f"{t + 125} m {x} {y} 0\n")


def frame(t):
    return f"{t} f 0 0 {t}\n"


def expect(run, checkpoints):
    for t, expected in checkpoints.items():
        pixels = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(pixels).hexdigest()
        assert len(pixels) == 320 * 200 * 4 and digest.startswith(expected), (t, digest)


def stage(game, work):
    run = directory(work, "eob3-")
    package_assets(game, run)
    return run


MENU = key(1300, 1) + frame(2500)
LOAD = MENU + click(2650, 130, 110) + frame(3500) + click(3750, 70, 19)


def check(exe, game, work):
    run = stage(game, work)
    events = LOAD + frame(12500) + click(12700, 167, 131) + frame(13300)
    events += click(13400, 146, 128) + frame(14200)
    trace = replay(exe, run, events)
    assert "rb INTRO.GFF " in trace and "rb TEXTPAT.FNT " in trace
    assert "rb SAVEGAME/ITEMS_01.BIN " in trace and "rb SAVEGAME/LVL03_01.BIN " in trace
    assert len(list((run / "SAVEGAME").glob("LVL*.TMP"))) == 13
    assert "exit " not in trace
    audio = re.search(r"OPL (\d+) PCM (\d+) peak (\d+)", trace)
    assert audio and all(int(value) > 0 for value in audio.groups())
    expect(run, {2500: "29c12c04c2b78cf5ccfb", 12500: "502c270943f2acf3ed67",
                 13300: "e66265223f48c638ad66", 14200: "79ab92e7c06776d9a232"})

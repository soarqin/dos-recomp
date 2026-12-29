"""Play through the opening and reach the original title controls."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for name in (
        "GAMEBMP", "GAMECITY", "GAMEDATA", "GAMEDRV", "GAMEFACE", "GAMEHELP",
        "GAMEMIDI", "GAMEQUES", "GAMERES", "GAMESAVE", "GAMEWIDE",
    ):
        shutil.copytree(game / name, run / name, ignore=shutil.ignore_patterns("B", "B.*")
                        if name == "GAMESAVE" else None)
    shutil.copyfile(game / "FSTAR.INI", run / "FSTAR.INI")
    return run


def key(t, scan=28):
    return f"{t} k 0 0 {scan}\n{t+50} k 0 0 {scan+128}\n"


def click(t, x, y, button=1):
    return f"{t-20} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+55} m {x} {y} 0\n"


TITLE = key(7300, 1) + key(8550, 1)
LOAD = TITLE + key(11800, 77) + key(12000)


def play(exe, run, events, frames):
    events += "".join(f"{t} f 0 0 {t}\n" for t in frames)
    events = sorted(events.splitlines(True), key=lambda s: int(s.split()[0]))
    trace = replay(exe, run, "".join(events), timeout=300)
    assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace), trace[-400:]
    for t, expected in frames.items():
        assert f"frame {t} module " in trace, trace[-400:]
        digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()[:16]
        print(run.name, t, digest, flush=True)
        assert digest == expected, (run, t, digest)
    return trace


def check(exe, game, work):
    trace = play(exe, prepare(game, work), TITLE + key(11800), {
        1000: "01e3a63620157b15",
        11700: "9d1f06c002edb08c",
        12300: "161607f3b03ab41a",
    })
    assert "exit 0 status 00" in trace and "frame 12300 module 1" in trace

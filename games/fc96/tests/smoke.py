"""Start a Shanghai career, save it and load it through a fresh process."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def play(exe, run, actions, frames, until=None):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, *args in actions:
        if len(args) == 1:
            scan = args[0]
            events.extend([(t, "k", 0, 0, scan), (t + 60, "k", 0, 0, scan + 128)])
        else:
            x, y, *button = args
            events.extend([(t - 240, "m", x, y, 0), (t, "m", x, y, button[0] if button else 1),
                           (t + 140, "m", x, y, 0)])
    if until:
        events.append((until, "m", 0, 0, 0))
    script = "".join(" ".join(map(str, e)) + "\n" for e in sorted(events))
    trace = replay(exe, run, script, timeout=300)
    for t, expected in frames.items():
        assert f"frame {t} module " in trace, trace[-500:]
        data = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:16]
        print(run.name, t, digest, flush=True)
        assert digest == expected, (run, t, expected, digest)
    assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace), trace[-500:]
    return trace


MENU = [(8500, 1)]  # Skip the title sequence after the animated logo.
NAME = MENU + [(12500, 327, 215), (21500, 149, 140),
               (22300, 38), (22500, 23), (22800, 10), (23000, 30), (23200, 2),
               (23600, 263, 257), (25500, 77), (25900, 28)]
TAKE = NAME + [(27000, 378, 238), (28300, 28), (29600, 202, 275)]
LOAD = MENU + [(12500, 320, 257), (13400, 28), (15100, 28)]


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    save = TAKE + [(31500, 372, 437), (33400, 218, 310), (35400, 28),
                   (37400, 400, 317), (39000, 1), (70000, 1)]
    trace = play(exe, run, save, {
        2500: "f8486a653743900e",   # START animation
        12000: "2b4ae9b99070e61c",  # Main menu
        31000: "81bcfd4ba7618793",  # Shanghai, round one
        37000: "06ca055a069a2ad1",  # Return from saving
        38300: "dd7f0bd620c623a6",  # Back to the main menu
    }, until=73000)
    assert "wb+ GAMESAVE/FC96SAVE.A " in trace and "exit 3 " in trace, trace[-500:]
    slot = run / "GAMESAVE/FC96SAVE.A"
    data = slot.read_bytes()
    assert len(data) == 126721 and data[4:19] == "1996年04月07日".encode("gbk") + b"\0"
    trace = play(exe, run, LOAD, {14700: "3433d2186fcb21cd", 16300: "721f55d6410f5027"})
    assert "rb GAMESAVE/FC96SAVE.A " in trace and slot.read_bytes() == data
    return run

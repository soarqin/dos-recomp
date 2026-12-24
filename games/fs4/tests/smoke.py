"""Check MIMIC program switches, audio, a normal save and a cold reload."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def clicks(*events):
    lines = []
    for t, x, y, *button in events:
        lines.extend((f"{t-35} m {x} {y} 0", f"{t} m {x} {y} {button[0] if button else 1}",
                      f"{t+70} m {x} {y} 0"))
    return "\n".join(lines) + "\n"


TITLE = clicks((800, 335, 190), (1800, 320, 200), (4000, 300, 200, 2))


def field(slot=1):
    return TITLE + clicks((10500, 300, 350), (13300, 250, 50 + slot * 20),
                          (17800, 300, 190), (19500, 350, 220))


MENU = field(15) + clicks((21800, 350, 220, 2))
SYSTEM = MENU + clicks((23200, 395, 330))
SAVE = SYSTEM + clicks((24100, 440, 310), (26900, 200, 70), (27900, 378, 190))
EXIT = clicks((30000, 300, 190), (30900, 350, 220, 2), (31800, 395, 330),
              (32600, 440, 350), (33700, 378, 190), (40300, 305, 370),
              (41700, 305, 370), (43000, 375, 330))


def play(exe, run, events, frames):
    events += "".join(f"{t} f 0 0 {t}\n" for t in frames)
    lines = sorted(events.splitlines(), key=lambda line: int(line.split()[0]))
    trace = replay(exe, run, "\n".join(lines) + "\n")
    for t, expected in frames.items():
        assert f"frame {t} module" in trace, trace[-500:]
        data = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:16]
        assert len(data) == 640 * 400 * 4 and digest == expected, (run, t, digest)
        print(run.name, t, digest, flush=True)
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    trace = play(exe, run, SAVE + EXIT + "47000 m 320 200 0\n", {
        9800: "2e09a8b71809c6cb",    # Title
        21300: "9b36427f5650086a",   # Stage 1, turn 2
        28900: "5db4c43088ecc03f",   # Save confirmed
        42500: "8a51c3a693c13d69",   # Quit prompt
    })
    assert "CD play 13 " in trace and re.search(r"PCM [1-9]\d* peak [1-9]", trace)
    assert "MIMIC 0300 save00.dat 10634" in trace and "MIMIC 0300 savefs.idx 210" in trace
    assert "exit 0 4c00 next 6" in trace
    assert (run / "SAVEFS.IDX").read_bytes()[:10] == b"\1\0\0\0\xcc\x07\1\0\1\0"
    assert len((run / "SAVE00.DAT").read_bytes()) == 10634
    trace = play(exe, run, field() + clicks((21800, 321, 207)), {
        21300: "9b36427f5650086a",
        23000: "27584803471c7f9a",   # Unit commands
    })
    assert "MIMIC 0202 save00.dat 10634" in trace

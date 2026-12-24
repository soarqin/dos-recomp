"""Check a title load, manual save, process exit and cold restart."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def click(t, x, y, button=1, duration=75):
    return f"{t-35} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+duration} m {x} {y} 0\n"


def clicks(*events):
    return "".join(click(*event) for event in events)


TITLE = clicks((500, 337, 190), (2100, 320, 190), (4000, 320, 190),
               (6000, 320, 190), (8000, 320, 190))


def load(slot):
    return TITLE + clicks((9400, 320, 350), (13200, 200, 50 + 20 * slot))


FIELD = clicks((19900, 320, 190), (21600, 310, 200))
MENU = FIELD + click(23000, 350, 220, 2)
SYSTEM = MENU + click(24100, 394, 330)
SAVE = SYSTEM + clicks((25200, 438, 310), (28000, 200, 70), (29000, 380, 190))
EXIT = clicks((32000, 300, 180), (33200, 350, 220, 2), (34300, 394, 330),
              (35400, 440, 350), (36500, 378, 190), (45400, 320, 370),
              (46400, 320, 370), (47300, 385, 333)) + "51000 m 300 190 0\n"


def play(exe, run, events, frames):
    events += "".join(f"{t} f 0 0 {t}\n" for t in frames)
    lines = sorted(events.splitlines(), key=lambda line: int(line.split()[0]))
    trace = replay(exe, run, "\n".join(lines) + "\n")
    for t, expected in frames.items():
        assert f"frame {t} module" in trace, trace[-400:]
        data = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:16]
        print(run.name, t, digest, flush=True)
        assert len(data) == 640 * 400 * 4 and digest == expected, (t, digest, expected)
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    trace = play(exe, run, load(15) + SAVE + EXIT, {
        300: "1cd74a6a842b99e6",    # Sound source
        2600: "4b0846323863e8cd",   # TGL logo
        9300: "8a02f7b8b62bf1f3",   # Title
        19500: "fd82b921f181b9ad",  # Stage 1
        22000: "3f9641d41e87b56d",  # Field
        31000: "2181435872b0afc2",  # Save confirmation
        45100: "af6367f687b64504",  # Title after exit
    })
    assert "exit 0 4c00 next 6" in trace, trace[-400:]
    assert "CD play 30318 length 11022" in trace and re.search(r"PCM [1-9]\d* peak [1-9]", trace)
    assert "MIMIC 0300 save00.dat 10634" in trace and "MIMIC 0300 savefs.idx 210" in trace
    assert (run / "SAVEFS.IDX").read_bytes()[:8] == b"\1\0\0\0\xcc\x07\1\0"
    assert len((run / "SAVE00.DAT").read_bytes()) == 10634
    trace = play(exe, run, load(1) + FIELD + click(23000, 315, 202), {
        19500: "fd82b921f181b9ad",
        22000: "3f9641d41e87b56d",
        23700: "7e23c19c83f0b69f",  # Unit commands
    })
    assert "MIMIC 0202 save00.dat 10634" in trace

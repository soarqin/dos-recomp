"""Replay a save, clean exit and cold reload on a writable copy."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def click(t, x, y, button=1, duration=70):
    return f"{t-35} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+duration} m {x} {y} 0\n"


def clicks(*events):
    return "".join(click(*event) for event in events)


def load(slot):
    return clicks((7600, 320, 350), (9900, 200, 70 + 20 * (slot - 1)))


def field(slot):
    return load(slot) + clicks((12700, 300, 190), (13700, 350, 220))


MENU = field(1) + click(14700, 350, 220, 2)
SYSTEM = MENU + click(15400, 395, 330)
SAVE = SYSTEM + clicks((16100, 440, 290), (18200, 200, 90), (19000, 377, 189))
EXIT = clicks((20600, 300, 190), (21300, 350, 220, 2), (21900, 395, 330),
              (22500, 440, 350), (23400, 378, 190), (29400, 320, 370),
              (30100, 320, 370), (30800, 376, 330))


def play(exe, run, events, frames):
    events += "".join(f"{t} f 0 0 {t}\n" for t in frames)
    lines = sorted(events.splitlines(), key=lambda line: int(line.split()[0]))
    trace = replay(exe, run, "\n".join(lines) + "\n")
    assert re.search(r"OPL [1-9]\d* PCM [1-9]\d* peak [1-9]", trace), trace[-250:]
    assert "failed" not in trace and "out of memory" not in trace, trace[-500:]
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
    trace = play(exe, run, SAVE + EXIT + "32600 m 320 200 0\n", {
        7400: "4412fc14a1a21356",    # Title and cursor
        14100: "1ad69e6bb08da000",   # Stage 1 field
        20300: "411bf168b6d68c47",   # Save complete
        28900: "4412fc14a1a21356",   # Back at the title
    })
    assert "exit 4c00" in trace and "MIMIC 0300 save01.dat 16234" in trace
    assert "MIMIC 0300 savefs.idx 210" in trace
    saved = (run / "SAVE01.DAT").read_bytes()
    assert len(saved) == 16234 and saved[24:26] == b"\x01\x00"
    assert (run / "SAVEFS.IDX").read_bytes()[18:24] == b"\xcc\x07\x01\0\x01\0"
    trace = play(exe, run, field(2) + click(14700, 300, 207), {
        12500: "f703e3fde1753b4f",
        14100: "1ad69e6bb08da000",
        15100: "e98b9746da81e2e0",   # Arc's command panel
    })
    assert "rb save01.dat " in trace

"""Save at camp, quit and load the new slot in a second process."""

import hashlib
import re
import struct

from common.replay import directory, replay
from ..generate import package_assets


def events(*actions):
    lines = []
    for t, *args in actions:
        if not args:
            lines.append(f"{t} f 0 0 {t}")
        elif len(args) == 1:
            scan = args[0]
            lines.extend((f"{t} k 0 0 {scan}", f"{t+65} k 0 0 {scan+128}"))
        else:
            x, y, *button = args
            lines.extend((f"{t-35} m {x} {y} 0", f"{t} m {x} {y} {button[0] if button else 1}",
                          f"{t+70} m {x} {y} 0"))
    return "\n".join(sorted(lines, key=lambda line: int(line.split()[0]))) + "\n"


TITLE = ((3700, 1),)
LOAD = TITLE + ((5500, 130, 80),)
FOREST = LOAD + ((6300, 140, 41),)
CAMP = FOREST + ((8500, 300, 187),)
OPTIONS = CAMP + ((9350, 110, 113),)
SAVE = OPTIONS + ((10200, 88, 48), (11100, 100, 45), (12000, 30), (12200, 28))
QUIT = ((14500, 70, 89), (15400, 31, 65), (17100,))
PARTY = 20 + 6 * 345


def play(exe, run, actions, frames, *, adlib=True):
    trace = replay(exe, run, events(*actions, *((t,) for t in frames)))
    if adlib:
        assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace), trace[-400:]
    else:
        assert "OPL 0 PCM 0 peak 0" in trace
    for t, expected in frames.items():
        assert f"frame {t} module" in trace, trace[-400:]
        data = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:16]
        assert len(data) == 320 * 200 * 4 and digest == expected, (run, t, digest)
        print(run.name, t, digest, flush=True)
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    original = (run / "EOBDATA0.SAV").read_bytes()
    trace = play(exe, run, SAVE + QUIT, {
        3000: "fc39653dfa91c68e",   # Street
        5300: "8f5db16e4f348254",   # Chinese menu
        8500: "967817655241562b",   # Forest and four portraits
        9000: "31a3d8bea105298a",   # Camp
        13000: "632adccdbb481260",  # Save confirmation
        15000: "72dc7bfe58c239db",  # Quit prompt
    })
    assert "exit 4c00" in trace and "wb+ EOBDATA1.SAV" in trace
    saved = (run / "EOBDATA1.SAV").read_bytes()
    assert len(saved) == len(original) == 46891 and saved[:2] == b"a\0"
    assert struct.unpack_from("<4H", saved, PARTY) == (4, 0, 171, 2)
    assert (run / "EOBDATA0.SAV").read_bytes() == original
    trace = play(exe, run, LOAD + ((6300, 105, 60), (8700, 33, 135), (10900, 14, 135)), {
        6000: "76a0267d6cf8e9a4",   # New slot
        8300: "d579f4ef706de98a",   # Restored party
        11400: "e2e1b9e39000b9a9",  # Turn left
    })
    assert "rb EOBDATA1.SAV " in trace and "rb FOREST.VCN " in trace

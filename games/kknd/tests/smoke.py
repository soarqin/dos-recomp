"""Normal startup, disc video, save and cold reload on the Chinese CD."""

import hashlib
import re

from common import replay
from ..generate import package_assets

SKIP = ((500, 1), (700, 1))
SAVE = ((1720, 621, 80), (1830, 326, 154), (1970, 295, 228),
        (2070, 37), (2110, 37), (2150, 49), (2190, 32), (2220, 28))
LOAD = ((870, 320, 295), (1040, 270, 260), (1100, 270, 260), (1170, 284, 390))


def events(*actions):
    rows = []
    for a in actions:
        if isinstance(a, int):
            rows.append((a, "f"))
        elif len(a) == 2:
            t, key = a
            rows.extend(((t, "k", key, 1), (t + 6, "k", key, 0)))
        else:
            t, x, y, *buttons = a
            rows.extend(((t, "m", x, y, 0), (t + 4, "m", x, y, buttons[0] if buttons else 1),
                         (t + 11, "m", x, y, 0)))
    rows.append((max(r[0] for r in rows) + 3, "q"))
    return "".join(" ".join(map(str, row)) + "\n" for row in sorted(rows))


def frame(run, tick, expected):
    digest = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if digest != expected:
        raise AssertionError(f"{run} frame {tick} differs: {digest}")


def battle(trace, level, tick):
    if not re.search(rf"^{tick} f pc=\w+ mode=101 level={level} funds=", trace, re.M):
        raise AssertionError(trace)
    if not re.search(r"KKND opens=[1-9]\d* peak=[1-9]\d* pcm=[1-9]\d* refills=[1-9]", trace):
        raise AssertionError(trace)


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    trace = replay.replay(exe, run, events(
        *SKIP, 240, 620, 850, (870, 315, 264), (1060, 225, 210), 1260, (1310, 1),
        1650, *SAVE, 2290,
    ))
    battle(trace, 2, 1650)
    frame(run, 240, "3e4dacfcb412ea854f3e96023ac7889b2f416e06a368bbe79c10427e0e98a9e9")
    frame(run, 620, "f395bf02c38c1a542086156132e12944151bcb8b32e63ddbb9502fbb0221a7c0")
    frame(run, 850, "ac650a00c7c8756cdabb2950a29e81338a62424836e7cb94ba702f525d825075")
    frame(run, 1260, "bddc4d25f261a9ad2870643daee15a20dc938734ea56570f4c83014ff096b2ed")
    initial = "3470ff1c66555cb932f4c77dd5c56ccd3af905c30fc8e6da8ea42c9b51ad2bfa"
    frame(run, 1650, initial)
    if (run / "save.lst").read_text().splitlines() != ["ActiveSlot=0", "Slot 0 = kknd 2"]:
        raise AssertionError("Missing first Survivors slot")
    save = (run / "game0.sav").read_bytes()
    if not save:
        raise AssertionError("Empty game0.sav")
    trace = replay.replay(exe, run, events(
        *SKIP, *LOAD, 1530, (1550, 336, 218), (1720, 200, 130), 2080,
    ))
    battle(trace, 2, 1530)
    frame(run, 1530, initial)
    frame(run, 2080, "ea2cf2fcf9538160d812bdfce94627438138b785a966e6b8e8b043d5957a1821")
    if (run / "game0.sav").read_bytes() != save:
        raise AssertionError("Reload changed the save")
    print(f"Survivors 1: restored {len(save)} bytes, matched battle and vehicle move")
    return run

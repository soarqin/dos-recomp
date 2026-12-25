"""Click through the opening and start a solo campaign as Medb."""

import hashlib
import re
import shutil

from common.replay import directory, replay

TITLE = [(6600, 285, 150)]
NEW = TITLE + [(8000, 262, 171), (8900, 280, 227)]
MEDB = NEW + [(9400, 245, 224), (10000, 495, 42), (10500, 567, 44), (11200, 425, 122)]
START = MEDB + [(12100, 274, 226), (12900, 274, 226)]
PAY = START + [(19200, 210, 332), (20000, 300, 220), (21200, 300, 220)]
LOAD = TITLE + [(8000, 250, 197), (8900, 210, 225), (9400, 370, 407)]


def stage(game, work):
    run = directory(work)
    shutil.copytree(game / "XM", run / "XM", ignore=shutil.ignore_patterns("*.EXE", "*.COM"))
    # Start with empty user slots in this private copy. Slot zero is
    # the hand-off between the menu and the campaign.
    keep = run / "XM/KEEP.DAT"
    data = bytearray(keep.read_bytes())
    assert len(data) == 176 and data[:4] == b"KEEP"
    data[6:24] = bytes(18)
    keep.write_bytes(data)
    return run


def play(exe, run, clicks, frames, *, modules="0123456", stop=None, ending=False):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, x, y, *button in clicks:
        events.extend([(t - 70, "m", x, y, 0), (t, "m", x, y, button[0] if button else 1),
                       (t + 90, "m", x, y, 0)])
    if stop:
        events.append((stop, "w", 0, 0, 0))
    if ending:
        events.append((0, "e", 0, 0, 7))
    script = "".join("%d %s %d %d %d\n" % row for row in sorted(events))
    trace = replay(exe, run, script, timeout=600, special=ending)
    assert re.findall(r"^\d+ load (\d+)", trace, re.M) == list(modules), trace[-1000:]
    assert "failed" not in trace, [line for line in trace.splitlines() if "failed" in line]
    assert re.search(r"OPL [1-9]\d* PCM [1-9]\d+ peak [1-9]", trace)
    for t, expected in frames.items():
        assert f"frame {t} module " in trace
        digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert digest == expected, (t, digest)
    return trace


def check(exe, game, work):
    trace = play(exe, stage(game, work), START, {
        4300: "3fb6dea30150f03f9aa6607b6e51db983e5c4c93081978709bcafe574ed11503",
        7200: "345c387135cd05619f016137007e14640e3134af269adba395eae0ebf5c6a224",
        18200: "64442f07320cc4a4813dd711bc3fcdc99b0e3d8d1405f9add3f4e4caf13ddea8",
    })
    assert "rb XM/KPWORLD0.DAT" in trace
    print("Verified opening, FM and PCM, champion selection and first tribute demand")

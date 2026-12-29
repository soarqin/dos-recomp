"""Boot through the title and wait for the first line of Chinese dialogue."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets

BOOT = "600 k 0 0 1\n700 k 0 0 129\n"


def click(ms, x, y, button=1, hold=45):
    return f"{ms} m {x} {y} {button}\n{ms + hold} m {x} {y} 0\n"


def key(ms, code, hold=90):
    return f"{ms} k 0 0 {code}\n{ms + hold} k 0 0 {code + 128}\n"


def frame(ms):
    return f"{ms} f 0 0 {ms}\n"


def pixels(run, ms, digest=None):
    data = (run / f"frame{ms}.raw").read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    assert len(data) == 320 * 200 * 4
    if digest:
        assert actual.startswith(digest), (ms, actual)
    return data


def fresh(game, work, name):
    run = directory(work, name + "-")
    package_assets(game, run)
    (run / "AUTOLOAD").write_bytes(b"\0\0")
    (run / "SNDDVR").write_bytes(b"\0\1")
    return run


START = BOOT + click(1800, 48, 174)


def check(exe, game, work):
    run = fresh(game, work, "smoke")
    trace = replay(exe, run, frame(500) + BOOT + frame(1650) + click(1800, 48, 174)
                   + frame(6400) + frame(11000))
    for ms, digest in [(500, "7ecc90be67d0"), (1650, "60cde311eb4b"),
                       (6400, "9cd1e7b67514"), (11000, "6b9558634a77")]:
        pixels(run, ms, digest)
    assert "rb TEXTPAT.PAT" in trace and "rb adlib.eff" in trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace)
    assert (run / "START.DAT").stat().st_size == 0xD682

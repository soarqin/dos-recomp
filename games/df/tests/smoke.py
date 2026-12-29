"""Cold boot through the colour prompt and check the original audio driver."""

import re
from hashlib import sha256

from common.replay import directory, replay
from ..generate import package_assets


def key(t, scan=2):
    return [(t, "k", 0, 0, scan), (t + 80, "k", 0, 0, scan + 128)]


def click(t, x, y, button=1):
    return [(t - 60, "m", x, y, 0), (t, "m", x, y, button), (t + 80, "m", x, y, 0)]


def startup():
    return sum((key(t) for t in (8500, 9200, 9900, 10600)), [])


def load_slot(slot=1):
    return startup() + click(12600, 390, 323) + click(16600, 464, 88 + slot * 16)


def play(exe, run, actions, frames):
    events = actions + [(t, "f", 0, 0, t) for t in frames]
    script = "".join("%d %s %d %d %d\n" % row for row in sorted(events))
    trace = replay(exe, run, script, timeout=300)
    for t, digest in frames.items():
        actual = sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual.startswith(digest), (run, t, actual)
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    trace = play(exe, run, startup() + click(12600, 390, 323), {
        9000: "ac7156d68012c017c075848a74986cf898f4854869c33798781b547feb70b849",
        12000: "ede15fb8021d014d6b0c7592433d6e3b437e6c34ae760921885ea10dbc57d909",
        24000: "5befcf0bf13950e99f55c7a06da617a42bb34c2e0ad960c7f2062f45f810b072",
    })
    assert "vector 08=0300:0118" in trace and "vector 09=1123:00fa" in trace
    assert "rb GAME16.DAT failed" in trace
    assert re.search(r"peak [1-9]\d*\s+MIDI [1-9]", trace), trace[-160:]

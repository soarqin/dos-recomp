"""Replay the normal boot, intro and title using an isolated resource tree."""

from hashlib import sha256

from common.replay import directory, replay


def click(t, x=320, y=200, button=1, hold=90):
    return [(t - 50, "m", x, y, 0), (t, "m", x, y, button), (t + hold, "m", x, y, 0)]


def title():
    return [(2750, "k", 0, 0, 2), (2850, "k", 0, 0, 130)] + click(4000) + click(8000)


def events(inputs, frames):
    shots = [(t, "f", 0, 0, t) for t in frames]
    return "".join("%d %s %d %d %d\n" % event for event in sorted(inputs + shots))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(exe, game, work):
    from ..generate import package_assets

    run = directory(work, "title-")
    package_assets(game, run)
    trace = replay(exe, run, events(title(), [1000, 2600, 7000, 9200]))
    assert "vector 08=0300:0118" in trace and "vector 0f=1af1:02bc" in trace
    assert "rb EVT/SC00.evt" in trace and "rb USO/S11" in trace
    assert "OPL 930 PCM 19495 peak " in trace, trace[-200:]
    assert digest(run / "frame1000.raw") == "cc179ab07eb9395a442bb2d55f77eba46210cde3fe234aac77e71a6b098a3461"
    assert digest(run / "frame9200.raw") == "85c10509f8cd2a01c62b55e386621b101392c0877f3e9c79c009a800c3d3b73f"

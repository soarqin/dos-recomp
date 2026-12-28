"""Run the native game with isolated resources and deterministic input."""

import hashlib
import re

from common.assets import copy_assets
from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    copy_assets(game, run, "*.DAT *.16P *.GK2")
    return run


def script(actions, frames):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, *args in actions:
        if len(args) == 1:
            key, = args
            events.extend([(t, "k", 0, 0, key), (t + 80, "k", 0, 0, key + 128)])
        else:
            x, y = args
            events.extend([(t, "m", x, y, 0), (t + 50, "m", x, y, 1), (t + 170, "m", x, y, 0)])
    return "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events))


def play(exe, run, actions, frames):
    trace = replay(exe, run, script(actions, frames))
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list("0123"), trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def clicks(points):
    return [(2000, 1)] + [(13000 + 700 * i, x, y) for i, (x, y) in enumerate(points)]


CENTER = (320, 220)
NEW = [CENTER] * 3 + [(320, 200), CENTER, (310, 218)] + [CENTER] * 3
COMMAND = "5cc53c039ad519cb2f258586a15252f6d2eb0db258c76297684a56ecff0a28a3"


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, clicks(NEW), {
        1000: "294b8a9e0ab414970bf46f85cca2aee45b44aafc32b821f53c3f14339e0a78bd",
        14000: "3d0fa364db2c505d9a2533fd46e1b8b439f7d62d05b97c53e8a746ce745fc58f",
        15500: "f5635c9cb1d4cfd76f417c48f0eb1ff46144670b2d8065fdf3f120761b8660e2",
    })
    assert "rb GENDATA1.DAT" in trace
    print("Verified the opening, FM audio, input and 1184 scenario selection")

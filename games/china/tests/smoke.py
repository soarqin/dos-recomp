"""Start a history game with the first ruler and check both VESA pages."""

import hashlib
import re

from common import replay
from ..generate import package_assets


def key(t, code=28):
    return f"{t} k {code} 1\n{t + 4} k {code} 0\n"


def click(t, x, y, button=1):
    return f"{t - 4} m {x} {y} 0\n{t} m {x} {y} {button}\n{t + 5} m {x} {y} 0\n"


def frame(run, tick, digest):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != digest:
        raise AssertionError(f"Unexpected frame {tick}: {actual}")


def history(difficulty=4):
    return (key(350) + click(780, 315, 220) + click(920, 315, 210 + 22 * difficulty)
            + click(1050, 310, 182) + key(1250) + key(1420))


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    trace = replay.replay(exe, run, history() + "1570 f\n1600 q\n")
    if "exit 0 tick 1600" not in trace or not re.search(
        r"audio peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d*", trace
    ):
        raise AssertionError(trace)
    frame(run, 1570, "c6bf1257f86f0fd0a7a047f9a7a7021d7cbd4a1eaffb20264d1aa61308c9d6da")
    print("Verified historical start, PCM effects and XMIDI")

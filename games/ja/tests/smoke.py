"""Start a campaign, recruit Gary and deploy in sector 60."""

import hashlib
import re

from common import replay
from ..generate import package_assets


def key(t, code=1):
    return f"{t} k {code} 1\n{t + 4} k {code} 0\n"


def click(t, x, y, button=1):
    return f"{t - 5} m {x} {y} 0\n{t} m {x} {y} {button}\n{t + 6} m {x} {y} 0\n"


def frame(run, tick, digest):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != digest:
        raise AssertionError(f"Frame {tick} differs: {actual}")


TITLE = key(450) + key(590)
OFFICE = TITLE + click(750, 155, 54) + click(890, 155, 84) + click(1050, 156, 114)
AIM = OFFICE + click(1230, 180, 120) + click(1450, 180, 107)
GARY = (AIM + click(1660, 209, 186) + click(1740, 40, 45) + click(1850, 165, 72)
        + click(1970, 30, 185) + click(2090, 228, 102) + click(2210, 228, 102))
MORNING = GARY + click(2450, 62, 143) + click(2580, 62, 143)
DEPLOY = (MORNING + click(3520, 156, 68) + click(3650, 154, 78)
          + click(3810, 296, 130) + click(3950, 293, 185) + click(4100, 148, 70)
          + click(4250, 294, 184) + click(4390, 294, 185) + click(4650, 228, 100))


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    trace = replay.replay(exe, run, DEPLOY + "5260 f\n5400 q\n")
    if "exit 0 tick 5400" not in trace or not re.search(
        r"audio peak=[1-9]\d* pcm=[1-9]\d{4,} midi=[1-9]\d{2,}", trace
    ):
        raise AssertionError(trace)
    frame(run, 5260, "95df1d0fcd3a91984e3c50a0952b89928b17c0e7184cde69165daef78521e40d")
    saves = [(run / name).read_bytes() for name in ("OFFICE.SAV", "DAY.SAV")]
    if [len(s) for s in saves] != [21896, 21896] or [s[0] for s in saves] != [0, 1]:
        raise AssertionError("Missing first-day save records")
    print("Verified recruitment, day transition, sector 60, PCM and XMIDI")
    return saves

"""Start, save, exit, cold load and spend $10 on a road."""

import hashlib
import re
import shutil

from common import replay

CITIES = ("HAPPYLND", "LAKELAND", "MAXISLND", "NEWCITY", "VOLCANO")


def prepare(game, run):
    for name in ("SC2000.CFG", "SC2000.DAT", "CHINESE.15", "MAXIS.CIM", "POSTCARD.CIM"):
        shutil.copyfile(game / name, run / name)
    for city in CITIES:
        shutil.copyfile(game / f"{city}.SC2", run / f"{city}.SC2")
    shutil.copytree(game / "SCENARIO", run / "SCENARIO")


def key(t, scan):
    return f"{t} k {scan} 1\n{t + 4} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t + 3} m {x} {y} {button}\n{t + 9} m {x} {y} 0\n"


def menu(t, x, y):
    return f"{t} m {x} 10 1\n{t + 30} m {x} {y} 1\n{t + 50} m {x} {y} 0\n"


def start(y):
    return "".join(key(t, 1) for t in (230, 310, 390)) + click(1600, 310, y)


def load(row):
    return start(172) + click(1700, 227, 199 + row * 16) + click(1750, 243, 379)


def region(run, tick, x, y, w, h, expected):
    # Hash stable controls, labels and balances without animated map sprites.
    bmp = (run / f"frame{tick}.bmp").read_bytes()
    if len(bmp) != 54 + 640 * 480 * 3 or bmp[:2] != b"BM":
        raise AssertionError(f"Bad 640x480 BMP at {tick}")
    digest = hashlib.sha256()
    for line in range(y, y + h):
        offset = 54 + ((479 - line) * 640 + x) * 3
        digest.update(bmp[offset:offset + w * 3])
    actual = digest.hexdigest()[:24]
    if actual != expected:
        raise AssertionError(f"{run} frame {tick} ({x},{y}) {actual} != {expected}")


def check(exe, game, work):
    run = replay.directory(work)
    prepare(game, run)
    # File > Save As. Replace the proposed filename, then dismiss the notification
    # so the game can finish rewriting the FORM length and close its file.
    name = "".join(key(2280 + 8 * i, 14) for i in range(12))
    name += "".join(key(2380 + 8 * i, s) for i, s in enumerate((44, 46, 23, 20, 21)))
    events = (load(0) + "2070 f\n2130 m 36 10 0\n2140 m 36 10 1\n"
              "2170 m 63 120 1\n2190 m 63 120 0\n" + click(2260, 347, 146)
              + name + click(2460, 237, 380) + key(2670, 28)
              + menu(3100, 30, 183) + "3210 f\n" + click(3250, 318, 259) + "3340 q\n")
    log = replay.replay(exe, run, events)
    if not re.search(r"exit 0 tick 32\d\d\b", log) or "3340 q" in log:
        raise AssertionError(log)
    region(run, 2070, 276, 113, 181, 14, "688606e252dff5df659423c5")
    region(run, 3210, 190, 204, 260, 40, "bc1121c24026f124786b51f7")
    city = next(p for p in run.iterdir() if p.name.upper() == "ZCITY.SC2").read_bytes()
    if (city[:4] != b"FORM" or city[8:12] != b"SCDH"
            or int.from_bytes(city[4:8], "big") != len(city) - 8 or b"HAPPYLND" not in city):
        raise AssertionError("Incomplete ZCITY.SC2")
    log = replay.replay(exe, run, load(5) + "2070 f\n" + click(2110, 23, 104)
                        + click(2150, 327, 262) + "2310 f\n2311 q\n")
    if not re.search(r"peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* songs=[1-9]\d* effects=[1-9]", log):
        raise AssertionError(log)
    region(run, 2070, 276, 113, 181, 14, "688606e252dff5df659423c5")
    region(run, 2310, 276, 113, 181, 14, "57f238138eab632d71f7218c")
    region(run, 2310, 86, 41, 148, 37, "ca1fa3666bd83f63183c6b3d")
    print("Verified Save As, menu exit, cold load, road ($19,218 -> $19,208), music and effects")

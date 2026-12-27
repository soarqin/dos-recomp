"""Boot both binaries and check the Chinese menu, audio and mouse."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for path in game.iterdir():
        if path.is_dir():
            shutil.copytree(path, run / path.name)
        elif path.suffix.upper() not in {".EXE", ".BAT", ".COM"}:
            shutil.copyfile(path, run / path.name)
    (run / "SAVE").mkdir(exist_ok=True)
    return run


SKIP = "1200 K 0 0 1\n"


def click(t, x, y, button=1):
    return f"{t-30} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+70} m {x} {y} 0\n"


def keys(t, *scans):
    return "".join(f"{t+300*i} k 0 0 {s}\n{t+300*i+40} k 0 0 {s+128}\n"
                   for i, s in enumerate(scans))


def play(exe, run, events, *frames):
    lines = (events + "".join(f"{t} f 0 0 {t}\n" for t in frames)).splitlines()
    events = SKIP + "\n".join(sorted(lines, key=lambda s: int(s.split()[0])))
    trace = replay(exe, run, events, timeout=180)
    for t in frames:
        assert f"frame {t} module 0" in trace
    return trace.lower()


def digest(run, t):
    return hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, click(6000, 133, 266), 5600, 6600)
    assert "prelude " in trace and "rb start/ssg.pck" in trace
    assert "rb data/china.da1" in trace
    assert re.search(r"pcm [1-9]\d* peak [1-9]", trace)
    assert int(re.search(r"midi (\d+)", trace)[1]) > 16
    assert digest(run, 5600) == "0edec48e4f3a67320362ac79670f73817e945c48be2fdf8271d48ae51760a8a1"
    assert "rb pics/marble.pck" in trace and digest(run, 6600) != digest(run, 5600)
    print("Chinese menu, load dialog, speech and music passed", flush=True)

"""Boot PLAY.BAT and exercise the campaign menus in an isolated installation."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def fresh(game, work, name="smoke"):
    run = directory(work, name + "-")
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() not in {".EXE", ".DLL", ".BAT", ".INI"}:
            shutil.copyfile(path, run / path.name.upper())
    return run


def play(exe, run, keys, frames, *, entry=None, skip_title=True):
    events = [(t, "f", t) for t in frames]
    if entry is None and skip_title:
        keys = [(4100, 1), (5000, 1), (6200, 1), *keys]
    elif entry is not None:
        events.append((0, "e", entry))
    for t, key in keys:
        events.extend([(t, "k", key), (t + 80, "k", key + 128)])
    script = "".join(f"{t} {op} 0 0 {arg}\n" for t, op, arg in sorted(events))
    trace = replay(exe, run, script)
    for t, expected in frames.items():
        if f"frame {t} module " not in trace:
            raise AssertionError(f"Stopped before {t} ms")
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        if actual != expected:
            raise AssertionError(f"Unexpected frame at {t} ms: {actual}")
    return trace


def check(exe, game, work):
    run = fresh(game, work)
    trace = play(exe, run, [], {
        2800: "d41cea7d6e9f9b8eea70a7d6644bdc14d2b340cfb754d0da827adc5d7d0f3d2f",
        7200: "a91580e89939ab2d5c74ef4a8b7164fa12994b8bad223a9f18bf4ba378676255",
        8500: "64ad703e68e08a0807c67061b1f32a902681938d09b69080e4d4410e20e13e50",
    })
    if "load 2" not in trace or "rb choose1.tpc " not in trace:
        raise AssertionError("WAR did not reach the campaign menu")
    if int(re.search(r"peak (\d+)", trace)[1]) < 1000:
        raise AssertionError("Silent title sequence")

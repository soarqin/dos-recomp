"""Launch from CD and load the original tutorial via the Chinese menus."""

import hashlib
import re
from pathlib import Path

from common import replay
from common.dos import checked_file, dos_file
from ..generate import package_assets

TUTORIAL = "03b5111da0414020480c3fd80cbe407e29307f6c661cef37bd8100e3ca6872ef"
# Escape through the publisher, developer and expansion movies.
SKIP = [(20, 1), (55, 1), (90, 1), (125, 1), (160, 1)]
LOAD = SKIP + [(370, 237, 222), (418, 526, 76), (460, 528, 70),
               (505, 376, 126), (551, 302, 388)]


def events(actions, frames, end):
    script = []
    for at, *args in actions:
        if len(args) == 1:
            script.extend([(at, f"k {args[0]} 1"), (at + 4, f"k {args[0]} 0")])
        else:
            x, y, *button = args
            for delay, state in ((0, 0), (3, button[0] if button else 1), (8, 0)):
                script.append((at + delay, f"m {x} {y} {state}"))
    script.extend((tick, "f") for tick in frames)
    if any(at >= end for at, _ in script):
        raise ValueError("Replay ends before the last event")
    script.append((end, "q"))
    return "".join(f"{tick} {op}\n" for tick, op in sorted(script))


def play(exe, dest, name, actions, *, exit_tick=None):
    frames = {}
    for line in Path(__file__).with_name("frames.txt").read_text(encoding="ascii").splitlines():
        case, tick, digest = line.split()
        if case == name:
            frames[int(tick)] = digest
    end = exit_tick or max(frames) + 1
    print(f"Playing {name}", flush=True)
    trace = replay.replay(exe, dest, events(actions, frames, end + 1 if exit_tick else end))
    if f"exit 0 tick {end}" not in trace:
        raise AssertionError(trace[-500:])
    for tick, expected in frames.items():
        frame = dest / f"frame{tick}.bmp"
        digest = hashlib.sha256(frame.read_bytes()).hexdigest()
        frame.replace(dest / f"{name}-{tick}.bmp")
        if digest != expected:
            raise AssertionError(f"{name} frame {tick}: {digest}")
    return trace


def check(exe, game, work):
    dest = replay.directory(work)
    package_assets(game, dest, saves=False)
    # Use an isolated slot list, independent of the player's other saves.
    data = checked_file(dos_file(game, "GAMES"), "TUTORIAL.GM1", {"TUTORIAL.GM1": TUTORIAL})
    (dest / "GAMES/TUTORIAL.GM1").write_bytes(data)
    trace = play(exe, dest, "tutorial", LOAD)
    if not re.search(r"peak=[1-9]\d* pcm=[1-9]\d* .*track=18 first=42", trace):
        raise AssertionError(trace[-500:])
    return dest

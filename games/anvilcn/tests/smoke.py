"""Start without saves, save through F2 and restore in a fresh process."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets


def events(*actions):
    lines = []
    for action in actions:
        if isinstance(action, int):
            tick = action
            lines.append(f"{tick} f")
        elif len(action) == 2 and isinstance(action[1], str):
            tick, command = action
            lines.append(f"{tick} {command}")
        elif len(action) == 2:
            tick, key = action
            lines.extend((f"{tick} k {key} 1", f"{tick + 8} k {key} 0"))
        else:
            tick, x, y, *button = action
            mask = button[0] if button else 1
            lines.extend((f"{tick - 5} m {x} {y} 0", f"{tick} m {x} {y} {mask}",
                          f"{tick + 8} m {x} {y} 0"))
    end = tick + 1
    return "\n".join([*lines, f"{end} q", ""])


SKIP = ((150, 1), (300, 1))
LOAD = (*SKIP, (600, 31, 50), (825, 285, 70))


def frame(run, tick, expected):
    digest = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if digest != expected:
        raise AssertionError(f"Unexpected frame {tick}: {digest}")


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    trace = replay(exe, run, events(
        *SKIP, (600, 155, 90), (1050, 50, 190), 1810,
        (1900, 60), (2100, 45, 68), (2180, 30), (2210, 28), 2300,
    ))
    audio = re.search(r"ANVIL_STD opens=(\d+) peak=(\d+) pcm=(\d+) midi=(\d+)", trace)
    if not audio or min(map(int, audio.groups())) <= 0:
        raise AssertionError(trace)
    print(audio.group())
    save = (run / "SAVES/save00.dat").read_bytes()
    if len(save) != 30911 or not save.startswith(b"a\0"):
        raise AssertionError("Missing slot 0 or unexpected save record")
    frame(run, 1810, "47260c2901d2403e3d21484fa0293d9ba5a0716a81cfb18e3d523260082927d1")
    frame(run, 2300, "fd71ceee0036321e57c00f6830004b68f1ebc147e60bc2cb1ec58c8765bb18bf")
    replay(exe, run, events(*SKIP, 550, LOAD[2], 740, LOAD[3], 940))
    frame(run, 550, "fb532417fbd8e5cb836baf54c7093086d94192521a80a30481294abb567a5065")
    frame(run, 740, "d73ff172522d4e230d5c93488eb5f0db7922e6ec014081f8cd12e056c20ff4c0")
    frame(run, 940, "a12993c6c7882a7c68b63eede47fdd2ae1887c4988f16a9e9881e805a51449cd")
    return run

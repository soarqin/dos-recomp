"""Continue a Chinese campaign, save it and reload it in a fresh process."""

import hashlib
import re

from common import replay
from common.dos import dos_file
from ..generate import package_assets

# Dismiss the title, enter JIN at the name prompt and skip the animated menu.
MENU = [(215, 1), (270, 57), (316, 36), (330, 23), (344, 49), (358, 28), (450, 57)]
CONTINUE = MENU + [(520, 62, 62), (620, 57)]


def file_menu(save, slot):
    y = 42 if save else 24
    row = y + 15 * (slot - 1)
    return [(890, 18, 5, 0), (945, 18, 5, 1), (995, 40, y, 1),
            (1030, 174, y, 1), (1060, 174, row, 1), (1090, 174, row, 0)]


def events(actions, frames, end):
    script = []
    for at, *args in actions:
        if len(args) == 1:
            script.extend([(at, f"k {args[0]} 1"), (at + 5, f"k {args[0]} 0")])
        elif len(args) == 2:
            x, y = args
            for delay, state in ((0, 0), (4, 1), (11, 0)):
                script.append((at + delay, f"m {x} {y} {state}"))
        else:
            x, y, buttons = args
            script.append((at, f"m {x} {y} {buttons}"))
    script.extend((tick, "f") for tick in frames)
    if max(t for t, _ in script) >= end:
        raise ValueError("Replay ends before last event")
    script.append((end, "q"))
    return "".join(f"{t} {op}\n" for t, op in sorted(script))


def play(exe, run, name, actions, frames, *, audio=True):
    end = max(frames) + 3
    trace = replay.replay(exe, run, events(actions, frames, end))
    (run / f"{name}.txt").write_text(trace, encoding="ascii")
    if f"exit 0 tick {end}" not in trace:
        raise AssertionError(f"{name} ended early\n{trace[-300:]}")
    if audio and not re.search(r"peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* songs=[1-9]", trace):
        raise AssertionError(f"{name} audio\n{trace[-300:]}")
    for tick, expected in frames.items():
        frame = run / f"frame{tick}.bmp"
        frame.replace(run / f"{name}-{tick}.bmp")
        digest = hashlib.sha256((run / f"{name}-{tick}.bmp").read_bytes()).hexdigest()
        if digest != expected:
            raise AssertionError(f"{name} frame {tick} got {digest}")
    print(name, trace.splitlines()[-2], flush=True)


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run, saves=True)
    save = run / "SAVE"
    target = dos_file(save, "JIN.H2")
    target.unlink(missing_ok=True)
    play(exe, run, "save", CONTINUE + file_menu(True, 2), {
        1180: "c24ed114e5c36afe52a550ac487b12c419aca81d738dbdad72533149ca30e15b",
    })
    data = dos_file(save, "JIN.H2").read_bytes()
    if len(data) != 420314 or data[:8] != b"\x03\x00\x01FULL\x00":
        raise AssertionError("Bad slot 2 record")
    play(exe, run, "reload", CONTINUE + file_menu(False, 2) + [(1210, 340, 250, 0)], {
        1460: "639b2cc036de28be86d6b96fa4889eb7492dc96d905d06ed2ccfd4e7a11492ee",
    })
    return run

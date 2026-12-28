"""Cold start, mouse, audio and save round trip on private copies."""

import re
from hashlib import sha256

from common.assets import copy_assets
from common.replay import directory, replay
from ..generate import package_assets

CABIN = "1e2a99fdad7c5013a72632c9c4e09b4c8f5a20907c6fac60b9cb5c99500bbab5"
TACTICAL = "46b61b8657d103e325c88278cb387ac748d572d707620a308270efdbcf961404"
ROOM = "7c70046003b93adc7a81e094dee851685272f67ccdb2ac8fdad8b7bd5cd0a97a"
MENU = [(15000, 300, 220)]


def prepare(game, work, *saves):
    run = directory(work, "macross-")
    package_assets(game, run)
    for slot in saves:
        copy_assets(game, run, f"MACROSS{slot}.SAV")
    return run


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(slot):
    return MENU + [(16000, 293, 311), (17000, 220, 135 + 16 * slot), (18000, 470, 317)]


def play(exe, run, clicks, frames, *, special=False):
    events = []
    for ms, x, y, *button in clicks:
        events.extend([(ms - 95, "m", x, y, 0), (ms, "m", x, y, button[0] if button else 1),
                       (ms + 65, "m", x, y, 0)])
    for ms in frames:
        events.append((abs(ms), "p" if ms < 0 else "f", 0, 0, ms))
        (run / f"frame{ms}.raw").unlink(missing_ok=True)
    events.sort(key=lambda e: (e[1] != "p", e[0]))
    script = "".join("%d %s %d %d %d\n" % event for event in events)
    trace = replay(exe, run, script, timeout=300, special=special)
    for ms, expected in frames.items():
        if expected:
            actual = digest(run / f"frame{ms}.raw")
            assert actual == expected, (ms, actual)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    leave_title = [(16000, 293, 327), (18900, 470, 320), (22000, 470, 193), (27000, 480, 320)]
    trace = play(exe, run, MENU + leave_title, {
        -4500: "2606047a5fb75d83f1601ac179b965c849d839aa04a83fa286dd8795798ce80d",
        14500: "d75636a9cf4d4241325b05c0faf2a43a9e1347615957c49308da902a74d462eb",
        21000: "a82ffc4d10125e5fcfc9f7c72ce46a60c378cc716dc18ddb95ef5169c7a2e066",
        35000: None,
    })
    assert "exit 1 status" in trace and "driver 2 at" in trace and "exit 0 status" in trace
    assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace)

    run = prepare(game, work, 0)
    original = run / "MACROSS0.SAV"
    if not original.exists() or digest(original) != CABIN:
        print("Skipping supplied cabin save (missing or changed)")
        return
    save = [(19500, 478, 172), (20500, 200, 168), (21400, 460, 320)]
    # The game asks several times whether to quit.
    leave = [(23000, 490, 239)] + [(t, 470, 193) for t in range(27000, 45000, 1500)]
    trace = play(exe, run, load(0) + save + leave, {19200: ROOM, 48000: None})
    assert "exit 0 status" in trace
    assert digest(run / "MACROSS2.SAV") == digest(original) == CABIN
    trace = play(exe, run, load(2), {19200: ROOM})
    assert trace.count("rb MACROSS2.SAV") >= 2

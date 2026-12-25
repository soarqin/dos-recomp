"""Save through the system menu, exit to DOS and reload in a new process."""

from struct import unpack_from

from common import replay
from . import campaign, smoke
from .campaign import load, save
from .smoke import click, frame, prepare


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = replay.directory(work, "roundtrip-")
    prepare(game, run)
    # Make slot two absent so the test requires a successful create.
    slot = run / "SAVE_1"
    slot.unlink(missing_ok=True)
    events = (
        click(700, 315, 221) + click(1100, 220, 149) + save(1420)
        + click(1740, 590, 290) + click(1800, 314, 414) + click(1880, 314, 253)
        + "2100 q\n"
    )
    # The original Watcom exit path calls INT 21h with AX=4C05h.
    trace = replay.replay(exe, run, events, expected_exit=5)
    if "exit 5 tick 1888" not in trace:
        raise AssertionError(trace)
    saved = slot.read_bytes()
    if len(saved) != 97957 or unpack_from("<I5H", saved, 12) != (3000000, 12, 3, 1, 1, 1):
        raise AssertionError("Unexpected starting cash, scenario, company or date")
    trace = replay.replay(exe, run, load(1) + "1100 f\n" + click(1150, 531, 230)
                          + "1240 f\n1260 q\n")
    if "exit 0 tick 1260" not in trace or slot.read_bytes() != saved:
        raise AssertionError(trace)
    frame(run, 1100, "2670d37fc0665d4767e31004d6acfa2f5b8626a9aeaa78ef1ac2583c5dc28140")
    frame(run, 1240, "f8700646cd602094cccb74f4091cab417a1c061c09015d95973d68f28acab67d")
    print("Verified save, exit, cold load and dispatch menu")
    campaign.check(exe, game, work)
    if replay.coverage_dir:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)

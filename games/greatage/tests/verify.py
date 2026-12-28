"""Save the next month, exit the batch and load that slot in a new process."""

from . import campaign, smoke


def keys(*groups):
    return [(t + i * 200, key) for t, *codes in groups for i, key in enumerate(codes)]


def load(slot):
    return keys((8500, 3, 28), (9700, slot + 1, 28), (11600, 2, 28))


def round_trip(exe, game, work):
    run = smoke.fresh(game, work)
    pair = [run / f"SAVE(9).DT{i}" for i in (1, 2)]
    for path in pair:
        path.unlink(missing_ok=True)
    # Command 15, save (1), slot 9, confirm. Reopen the system menu and exit (8).
    route = load(1) + keys(
        (28000, 2, 6, 28), (29100, 2, 28), (30000, 10, 28), (30900, 21, 28),
        (32300, 2, 6, 28), (33400, 9, 28), (34300, 21, 28),
    )
    trace = smoke.play(exe, run, route, {
        28000: "e7b82a45487079a272182c28be2fa114ed344a5b52cdca0faa3cf154a9e4f4fd",
        30000: "2a1b1f4e0d2470dfec5de6d4c8d731e50982fcd10f9ad7e213f5c4ec057c6fdf",
    })
    if "exit 4 " not in trace or "wb+ save(9).dt1 " not in trace:
        raise AssertionError("Save or return from PLAY.BAT failed")
    if [p.stat().st_size for p in pair] != [14683, 18291] or pair[0].read_bytes()[2] != 8:
        raise AssertionError("Incomplete August save")
    trace = smoke.play(exe, run, load(9), {
        11500: "2ca476f198b663e886360101882ac0958f958232b116c1e572dcb4aae29fca6e",
    })
    if any(f"rb+ save(9).dt{i} " not in trace for i in (1, 2)):
        raise AssertionError("Cold load did not read both parts")


def check(exe, game, work):
    smoke.check(exe, game, work)
    round_trip(exe, game, work)
    campaign.check(exe, game, work)

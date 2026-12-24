"""Exercise the menu, three chapters and both endings in isolated game copies."""

import os
from concurrent.futures import ThreadPoolExecutor

from common.replay import directory
from . import campaign, checkpoints, routes, smoke
from .smoke import clicks, field, package_assets, play


def title(exe, run, original, name, events, stop):
    trace = play(exe, run, events + f"{stop} m 300 190 0\n", checkpoints.MENUS[name])
    if name == "tracks":
        for track in (3, 11, 15, 22):
            assert f"CD play {track} " in trace
    if name == "intro":
        assert "CD play 2 " in trace
    if name == "new":
        assert "stage01.unt" in trace and "MIMIC 0300 save14.dat 10634" in trace
    if name == "sound":
        assert "MIMIC 0300 mconf.dat 12" in trace


def command(exe, run, original, chapter, stage, name, events, stop):
    if stage == 1:
        (run / "SAVE00.DAT").write_bytes(original)
        index = bytearray((run / "SAVEFS.IDX").read_bytes())
        index[:14] = index[-14:]
        (run / "SAVEFS.IDX").write_bytes(index)
    else:
        campaign.encounter(run, original, stage)
    time, *expected = checkpoints.COMMANDS[name]
    trace = play(exe, run, events + f"{stop} m 300 190 0\n", {time: expected[chapter]})
    if name == "turn":
        if stage == 1:
            assert "MIMIC 0300 save14.dat 10634" in trace
        else:
            assert "CD play 7 " in trace and "4c00 next 1" in trace


def battle(exe, run, original, stage, weapon=46):
    campaign.encounter(run, original, stage, hp=1)
    campaign.party(run, stage, weapon)
    attack = 270 if stage <= 15 or weapon == 18 else 250
    target = 145 if stage == 40 else 174
    events = field() + clicks((21800, 321, 207), (22700, 480, attack), (23700, 320, target))
    if stage == 40:
        trace = play(exe, run, events + routes.advance(27700, 300000), checkpoints.ENDINGS[weapon])
        assert "exit 4 4c00 next 1" in trace and "ending.msg" in trace
        assert f"CD play {20 if weapon == 46 else 21} " in trace
    else:
        stop = 115000 if stage <= 15 else 86000
        trace = play(exe, run, events + routes.advance(27700, stop), checkpoints.STAGES[stage])
        if stage == 15:
            assert "exit 2 4c00 next 3" in trace and "stage16.unt" in trace
            assert "MIMIC 0300 save14.dat 10634" in trace


def move(exe, run, original, stage):
    campaign.encounter(run, original, stage, hp=1)
    campaign.party(run, stage)
    events = field() + clicks(*campaign.approach(run, stage)) + routes.advance(25900, 79000)
    trace = play(exe, run, events, checkpoints.GOALS[stage])
    if stage == 29:
        assert "exit 3 4c00 next 4" in trace and "stage30.unt" in trace
        assert "MIMIC 0300 save14.dat 10634" in trace


def duel(exe, run, original, stage, ally, row, expected):
    target = campaign.duel(run, original, stage, ally, row)
    events = field() + clicks((21800, 321, 207), (22700, 480, 270), (23700, 320, target))
    play(exe, run, events + routes.advance(27700, 49500), {27000: expected})


def defend(exe, run, original, stage, ally, row, time, expected):
    campaign.duel(run, original, stage, ally, row)
    slot = run / "SAVE00.DAT"
    data = bytearray(slot.read_bytes())
    # Leave enough health to counter and place experience just below a level.
    campaign.put(data, campaign.unit(1) + 30, 130, 130, 899, 36, 22, 36, 24, 26)
    slot.write_bytes(data)
    events = field() + clicks((21800, 350, 220, 2), (23200, 395, 230), (24600, 400, 190))
    play(exe, run, events + routes.advance(26200, 51000), {time: expected})


def inventory(exe, run, original, chapter, stage, mode):
    campaign.encounter(run, original, stage, 0)
    slot = run / "SAVE00.DAT"
    data = bytearray(slot.read_bytes())
    campaign.put(data, campaign.unit(1) + 32, 5)
    events = field() + clicks((21800, 321, 207))
    if mode == 20:
        campaign.put(data, campaign.unit(1) + 16, 14, 15, 16, 17)
        events += clicks((22900, 480, 290), (25000, 315, 130), (27100, 320, 190),
                         (31000, 290, 330), (32500, 320, 190))
    else:
        # Twelve (item, quantity) records after the units. Modes 0-11 use
        # individual items. Modes 12-15 inspect or sell one, five or ten herbs.
        for i in range(12):
            campaign.put(data, 6786 + 4 * i, i + 1, 1 if i else 12)
        row = mode if mode < 12 else 0
        y = 70 + 20 * row if mode < 12 else (50, 90, 110, 130)[mode - 12]
        events += clicks((22900, 480, 310), (26600, 190, 90 + row * 20), (28500, 280, y))
        if mode >= 13:
            events += clicks((31000, 370, 250))
        else:
            events += clicks((31000, 315, 205))
        events += clicks((32300, 310, 190), (33500, 380, 190))
    slot.write_bytes(data)
    time, *expected = checkpoints.INVENTORY[mode]
    play(exe, run, events, {time: expected[chapter]})


def shop(exe, run, original, stage, gold, x, expected):
    select = campaign.shop(run, original, stage, gold)
    events = field() + clicks(select, (23000, 485, 270), (25200, 310, 130),
                              (27300, x, 190), (29600, 320, 200))
    if stage == 35:
        events += routes.advance(31000, 43000)
    trace = play(exe, run, events, {28900: expected})
    if stage != 35:
        assert "CD play 17 " in trace


def heal(exe, run, original, stage, expected):
    campaign.support(run, original, stage)
    events = field() + clicks((21800, 321, 207), (22700, 480, 270), (23700, 320, 174))
    play(exe, run, events + routes.advance(30000, 43500), {31000: expected})


def saves(exe, run, original, stage):
    campaign.encounter(run, original, stage)
    if stage == 1:
        # Overwrite an occupied manual slot with the original turn-two army.
        trace = play(exe, run, smoke.SAVE, {
            27600: "f5d8b294520476f0", 29500: "fef7bcaf65d3498e",
        })
        assert "MIMIC 0300 save00.dat 10634" in trace
        assert (run / "SAVE00.DAT").read_bytes() == original
    else:
        # Load a different chapter from the field without quitting to the title.
        events = smoke.SYSTEM + clicks((24100, 440, 290), (26500, 220, 70), (29000, 380, 190))
        trace = play(exe, run, events, {25600: "bd52716244bf6b06", 35000: "528e65e8b2ef2632"})
        assert "exit 2 4c00 next 4" in trace and "MIMIC 0202 save00.dat 10634" in trace


def treasure(exe, run, original):
    # The first 10-byte chest record at 10434 refers to (17, 19).
    data = bytearray(original)
    campaign.move_unit(data, 1, 17, 18)
    campaign.put(data, 0, 8, 12)
    (run / "SAVE00.DAT").write_bytes(data)
    index = bytearray((run / "SAVEFS.IDX").read_bytes())
    index[:14] = index[-14:]
    (run / "SAVEFS.IDX").write_bytes(index)
    events = field() + clicks((21800, 310, 208), (23000, 480, 270), (24700, 340, 237),
                              (26800, 390, 230), (29000, 295, 190), (31100, 300, 190))
    play(exe, run, events, {28200: "cc6004e8eef249e1", 30000: "6fa52e9dc9d08fbd"})


def check(exe, game, work):
    smoke.check(exe, game, work)
    jobs = [(battle, 40, weapon) for weapon in checkpoints.ENDINGS]
    jobs.extend((title, *case) for case in routes.menu_cases())
    for chapter, stage in enumerate((1, 16, 32)):
        jobs.extend((inventory, chapter, stage, mode) for mode in checkpoints.INVENTORY)
        jobs.extend((command, chapter, stage, *case) for case in routes.actions(stage))
    jobs.extend((battle, stage) for stage in checkpoints.STAGES)
    jobs.extend((move, stage) for stage in campaign.GOALS)
    jobs.extend((duel, *case) for case in checkpoints.DUELS)
    jobs.extend((defend, *case) for case in checkpoints.DEFENSE)
    jobs.extend((shop, *case) for case in checkpoints.SHOPS)
    jobs.extend((heal, stage, digest) for stage, digest in checkpoints.HEAL.items())
    jobs.extend(((saves, 1), (saves, 30), (treasure,)))

    def batch(cases):
        run = directory(work, "campaign-")
        package_assets(game, run)
        pristine = {path: path.read_bytes() for path in run.glob("*.DAT")}
        pristine[run / "SAVEFS.IDX"] = (run / "SAVEFS.IDX").read_bytes()
        for test, *args in cases:
            for path, data in pristine.items():
                path.write_bytes(data)
            test(exe, run, pristine[run / "SAVE14.DAT"], *args)

    # One writable directory per worker, a fresh guest process per route.
    count = min(os.cpu_count() or 1, 12)
    with ThreadPoolExecutor(count) as workers:
        list(workers.map(batch, (jobs[i::count] for i in range(count))))

"""Start a new party, save through camp, exit, and reload in a new process."""

from common import replay as runs
from common.replay import replay
from . import scenarios, smoke
from .smoke import MENU, click, expect, frame, key, stage


def party():
    # Male human fighter, first alignment and first unused portrait. Reroll,
    # accept, and give each fighter a distinct one-letter name.
    events = key(1300, 1) + click(2500, 140, 125)
    for i in range(4):
        t = 8500 * i
        events += click(t + 3850, 30 if i % 2 == 0 else 96, 78 if i < 2 else 140)
        if not i:
            events += frame(4450)
        events += click(t + 4650, 200, 85)
        if not i:
            events += frame(5450)
        events += click(t + 5600, 165, 85) + click(t + 6600, 170, 86)
        events += click(t + 7600, 194, 80) + click(t + 8550, 162, 73)
        events += click(t + 9800, 202, 90) + key(t + 11000, 30 + i) + key(t + 11300, 28)
    return events + frame(38500) + click(39100, 65, 193) + frame(55000)


def save_and_exit():
    events = click(55500, 304, 188) + frame(57000) + click(57800, 132, 38)
    events += frame(58800) + click(59600, 74, 30)
    for i, scan in enumerate((20, 18, 31, 20, 28)):  # test, Enter
        events += key(61200 + 200 * i, scan)
    return (events + frame(62500) + click(64000, 86, 103) + frame(64500)
            + click(66700, 88, 92) + frame(68000))


def reload_party():
    # Continue, Down twice to slot three, Enter.
    return (MENU + click(2650, 130, 110) + key(3800, 80) + key(4200, 80) +
            frame(4500) + key(4700, 28) + frame(14000))


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = stage(game, work)
    trace = replay(exe, run, party() + save_and_exit())
    assert "exec MGA.OVL " in trace and "rb CHARGEN/CHARPICS.BMP " in trace
    assert "exit 4c00" in trace
    saves = run / "SAVEGAME"
    assert (saves / "SAVEGAME.DIR").read_bytes().splitlines()[2] == b"test"
    files = ["ITEMS"] + [f"LVL{i:02}" for i in range(1, 15)]
    assert all((saves / f"{name}_03.BIN").stat().st_size for name in files)
    assert not (run / "CHARGEN/EOB3.SCR").exists()
    expect(run, {4450: "8d45b30eb5ff5a31956f", 5450: "bab856e56e9148e154c3",
                 38500: "02bf779501700e7111ce", 55000: "b2a020ff41cf56ff90e3",
                 62500: "e950543a8286d0f55d3f", 64500: "1e0525a32b99212604ac"})

    events = reload_party() + click(14500, 167, 131) + frame(15100)
    events += click(15300, 147, 129) + frame(16100)
    events += click(16300, 146, 130) + click(17200, 233, 26, 2) + click(17500, 304, 26, 2)
    events += frame(17900) + click(18200, 146, 128) + frame(18800)
    events += click(19100, 232, 26, 2) + click(19400, 304, 26, 2) + frame(20100)
    events += click(21200, 146, 130) + frame(28000)
    # Stop fighting and allow the encounter to reach the party defeat menu.
    events += frame(180000) + frame(360000) + click(361000, 86, 91) + frame(363000)
    # The cursor initially selects an empty slot. After its warning,
    # select Quick Start and check the portraits change back to that party.
    events += key(364000, 28) + frame(366000) + click(367000, 70, 19, 0)
    events += click(367600, 71, 19) + frame(369000) + frame(381000)
    trace = replay(exe, run, events, timeout=240)
    assert "rb SAVEGAME/ITEMS_03.BIN " in trace and "rb SAVEGAME/LVL03_03.BIN " in trace
    assert "PCM 94c20 1024" in trace
    expect(run, {14000: "0055ce76c20d560ccbe1", 15100: "84266de89cbcd5a177ea",
                 16100: "bb860e066222f900693d", 17900: "887f331597cbe807b99b",
                 18800: "34e399089d4584339034", 28000: "4fd810142aea8d60f606",
                 180000: "8124190761e22f418f82", 360000: "aab38019d06caa5bc60e",
                 366000: "8495698a842c21253dce", 381000: "8d9dcd5aaf02188225b7"})
    assert "rb SAVEGAME/ITEMS_01.BIN " in trace and "rb SAVEGAME/LVL03_01.BIN " in trace
    scenarios.menus(exe, game, work)
    scenarios.camp(exe, game, work)
    scenarios.inspect_party(exe, game, work)
    movies(exe, game, work)


def movies(exe, game, work):
    # CINE's last three selectors occur later in the campaign. Only the
    # unmodified first launch is eligible for gameplay coverage.
    cases = [
        ("INTRO", {35000: "8f3627b1aa81734b2622", 100000: "5bb6c0ebe6b4ae17b96e"}, 130000),
        ("LICH", {18000: "ee757b63730b79ceb1d3"}, 35000),
        ("DARK", {18000: "da95a16e6609f97ee111"}, 51000),
        ("FINALE", {35000: "4898715d17e6bb20d320", 100000: "774c69c0e60ab03788d3"}, 130000),
    ]
    for i, (archive, checks, end) in enumerate(cases, 1):
        if i > 1 and runs.coverage_dir is None:
            break
        run = stage(game, work)
        events = f"0 e 0 0 {i}\n" if i > 1 else ""
        events += "".join(frame(t) for t in checks) + frame(end)
        trace = replay(exe, run, events, special=i > 1, timeout=180)
        assert f"rb {archive}.GFF " in trace and "console Mel Fatal" not in trace
        assert f"frame {end} module 0" in trace
        expect(run, {**checks, end: "29c12c04c2b78cf5ccfb"})

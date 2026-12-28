"""Exercise the campaign menus and restart with a save made by the native build."""

import hashlib
from concurrent.futures import ThreadPoolExecutor

from common import replay

from . import smoke
from .commands import commands
from .routes import campaigns, revisions, tactics
from .smoke import CENTER, COMMAND, NEW, clicks, play, prepare


# Pick Mongols, watch wars, skip duels, aggressive AI. Refuse two demands.
DEMAND = (470, 205)
YES = (590, 56)
SYSTEM = (590, 327)
START = (
    NEW + [(320, 250)] * 2 + [CENTER] * 2 + [(325, 230)] + [CENTER] * 4
    + [DEMAND] * 2 + [CENTER] * 4 + [DEMAND] * 8 + [YES] + [CENTER] * 3
)
SAVE = [SYSTEM, (590, 295), (320, 240), (320, 170), CENTER]
LOAD = [(330, 240), (330, 260), (330, 239)] + [CENTER] * 9


def campaign(exe, game, work):
    run = prepare(game, work)
    save = run / "SAVEDATA.GK2"
    # Reset only the third slot in the private copy.
    before = bytearray(save.read_bytes())
    before[3] = 0
    before[66:96] = b"-" * 29 + b"\0"
    before[16316:24396] = bytes(8080)
    save.write_bytes(before)
    actions = clicks(START + SAVE + [SYSTEM, YES, YES])
    actions += [(45000 + i * 700, 585, 91) for i in range(4)]
    actions += [(51500, 28), (53000, 28)]
    trace = play(exe, run, actions, {
        37400: COMMAND,
        40900: "6a06f704b43f29ad65ffca088587c0f5b24a6210a4941a9923b15cbb78933988",
    })
    assert "rb+ SAVEDATA.GK2" in trace and "exit 0 4c00" in trace, trace
    saved = save.read_bytes()
    assert saved[3] == 1 and saved[66:73] == b"S1 1184"
    assert len(saved) == len(before) and any(saved[16316:24396])
    assert saved[156:16316] == before[156:16316] and saved[24396:] == before[24396:]
    trace = play(exe, run, clicks(LOAD), {18300: COMMAND})
    assert "rb SAVEDATA.GK2" in trace and save.read_bytes() == saved
    print("Verified the 1184 campaign, slot 3, DOS shutdown and cold restart")
    return run


def check(exe, game, work):
    smoke.check(exe, game, work)
    source = campaign(exe, game, work)
    cases = [*campaigns(), *revisions(source), *tactics(LOAD), *commands(LOAD)]
    if replay.coverage_dir is not None:
        # Ask the KOEI shell to run END in place of MAIN. No campaign
        # victory is claimed for this test.
        ending = [(2000, 1), (361000, 28), (364000, 28), (369000, 28)]
        frames = {300000: "004436d22b921a45dc38", 360000: "c9780011e1f03fcb2e2f"}
        cases.append(("ending", ending, frames))

    def exercise(case):
        name, actions, frames = case
        run = prepare(source, work)
        script = smoke.script(actions, frames)
        if name == "ending":
            script = "0 e 0 0 1\n" + script
        trace = replay.replay(exe, run, script, special=name == "ending", timeout=420)
        assert "failed" not in trace, (name, trace)
        if name == "ending":
            assert "exit 4 4c00" in trace and "exit 0 4c00" in trace, trace
        for at, digest in frames.items():
            actual = hashlib.sha256((run / f"frame{at}.raw").read_bytes()).hexdigest()
            assert actual.startswith(digest), (name, at, actual, run)
        print(f"Verified {name} in {run.name}", flush=True)

    # Each worker starts a separate native process in its own game copy.
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(exercise, cases))

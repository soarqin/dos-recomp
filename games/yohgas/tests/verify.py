"""Normal DOS menu selections and saved-game checks."""

from itertools import chain
from pathlib import Path

from common.dos import checked_file, dos_file
from common.replay import directory, replay
from ..generate import package_assets
from . import smoke
from .smoke import click, digest, events
from .routes import cold, command, extended, keyboard_routes, survey

SLOTS = {
    "YOHGAS.SV1": "489c52bd975814157c028e8b3178174bb08bd2967c45510145baead130876652",
    "YOHGAS.SV2": "0b37df534e0ec0b110cc2d7fd8b18fe7d8d94d0cea12c0fda1a3ebbcb8aad964",
}


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "saves-")
    package_assets(game, run)
    for name in SLOTS:
        (run / "SAVE" / name).write_bytes(checked_file(dos_file(game, "SAVE"), name, SLOTS))
    save = command(4) + click(17000, 230, 178) + click(18000, 475, 100)
    trace = replay(exe, run, events(save, [13001, 15100, 17530, 18630]))
    assert "rb+ Save/Yohgas.Sv3" in trace
    assert digest(run / "SAVE/YOHGAS.SV3") == "0f433d584cc15156cea6d6ac98370b15981ed8cf0a624458a71642e59337f4fe"
    assert digest(run / "frame13001.raw") == "c02c5d9e37fba22a736350ca7f9a2cdbe16477f01c8f366da07a0e448e61ca3c"
    trace = replay(exe, run, events(cold(3), [13003]))
    assert "rb EVT/MAP01.EVT" in trace and "rb MAP/MAP28.MFL" in trace
    assert digest(run / "frame13003.raw") == "4d6596b6a48ac7fd53d65e43630ad0e22f2741629225a42f57fba0e1797d8a2d"
    trace = replay(exe, run, events(cold(2), [13002]))
    assert "rb EVT/MAP04.EVT" in trace and "rb USO/S10" in trace
    assert digest(run / "frame13002.raw") == "f30cad5bb24c17c53b7c9c46cc4d516675a5025a28e609e9098fe35ed7b249fd"

    # Keep the two base checkpoints untouched. Only slot five is replaced
    # between processes. No executable, resource or event file changes.
    expected = {}
    for line in Path(__file__).with_name("frames.txt").read_text().splitlines():
        name, t, value = line.split()
        expected.setdefault(name, {})[int(t)] = value

    first, second = ((run / "SAVE" / name).read_bytes() for name in SLOTS)
    for name, slot, inputs, t in chain(survey(second), extended(first, second), keyboard_routes(second)):
        (run / "SAVE/YOHGAS.SV5").write_bytes(slot)
        shots = expected.pop(name)
        assert t in shots
        print(f"Yohgas: {name}", flush=True)
        trace = replay(exe, run, events(inputs, shots), timeout=180)
        assert "failed" not in trace, trace[-500:]
        for time, value in shots.items():
            frame = run / f"frame{time}.raw"
            assert digest(frame) == value, (name, time, digest(frame))
            frame.rename(run / f"{name}-{time}.raw")
        if name == "name":
            assert "load 2" in trace and "exit 2 status 00" in trace
        if name == "back":
            assert "exit 2 status 01" in trace
        if name == "keys":
            assert "rb USO/S15" in trace and trace.count("rb USO/S11") == 2
        if name == "jukebox":
            assert len({line for line in trace.splitlines() if line.startswith("rb USO/S")}) == 19
        if name == "music":
            assert "rb USO/S20" in trace and "rb USO/S01" in trace
        if name in ("victory", "retreat"):
            assert "rb EVT/BTL.evt" in trace and trace.count("rb EVT/MAP04.EVT") == 2
        if name == "defeat":
            assert "rb EVT/SC00.EVT" in trace
        if name.startswith("ending"):
            assert f"rb EVT/END0{name[-1]}.EVT" in trace
            assert "rb GPC/IDES95.GPC" in trace and "rb GPC/ED_03.GPC" in trace
    assert not expected
    for name, value in SLOTS.items():
        assert digest(run / "SAVE" / name) == value
